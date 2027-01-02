import importlib.util
import json
import os
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github" / "workflows" / "build-release.yml").read_text(encoding="utf-8")
SETUP = (ROOT / "scripts" / "setup-macos-cross.sh").read_text(encoding="utf-8")

spec = importlib.util.spec_from_file_location("bundle_macos_cross", ROOT / "scripts" / "bundle-macos-cross.py")
bundle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)


def fake_macho(cputype, libs, minos=(11, 0), filetype=2):
    commands = b""
    for lib in libs:
        name = lib.encode() + b"\0"
        size = (24 + len(name) + 7) // 8 * 8
        commands += struct.pack("<IIIIII", 0x0C, size, 24, 2, 0, 0) + name.ljust(size - 24, b"\0")
    raw_minos = (minos[0] << 16) | (minos[1] << 8)
    commands += struct.pack("<IIIIII", 0x32, 24, 1, raw_minos, raw_minos, 0)
    ncmds = len(libs) + 1
    header = struct.pack("<IiiIIIII", 0xFEEDFACF, cputype, 0, filetype, ncmds, len(commands), 0, 0)
    return header + commands


SYSTEM_LIBS = [
    "/System/Library/Frameworks/WebKit.framework/Versions/A/WebKit",
    "/System/Library/Frameworks/AppKit.framework/Versions/C/AppKit",
    "/System/Library/Frameworks/Foundation.framework/Versions/C/Foundation",
    "/usr/lib/libSystem.B.dylib",
]


class MacosCrossWorkflowTest(unittest.TestCase):
    def test_both_macos_targets_fall_back_to_linux_cross_build(self):
        self.assertEqual(WORKFLOW.count('"fallback_os": "ubuntu-24.04",\n                  "fallback_bundles": "app,dmg"'), 2)
        self.assertNotIn('"fallback_os": "macos-latest"', WORKFLOW)
        self.assertIn("timeout-minutes: ${{ startsWith(matrix.platform, 'macos-') && 45 || 90 }}", WORKFLOW)

    def test_unsigned_release_keeps_native_macos_arm64_with_cross_fallback(self):
        # Run the embedded "Select build platforms" script so unsigned releases
        # keep macos-arm64 in the parallel native matrix while retaining the
        # Linux cross-build fallback for when a macOS runner cannot be acquired.
        step = WORKFLOW.split("      - name: Select build platforms", 1)[1].split(
            "\n      - name: Generate release metadata", 1
        )[0]
        script = textwrap.dedent(step.split("        run: |\n", 1)[1])
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "github_output"
            env = os.environ.copy()
            env.update(
                {
                    "PLATFORMS": "windows-x64,windows-arm64,linux-x64,linux-arm64,macos-x64,macos-arm64,android,ios",
                    "PUBLISH_UNSIGNED_PRERELEASE": "false",
                    "PUBLISH_UNSIGNED_RELEASE": "true",
                    "GITHUB_OUTPUT": str(output),
                }
            )
            subprocess.run(
                [sys.executable, "-c", script],
                check=True,
                env=env,
                capture_output=True,
                text=True,
            )
            outputs = dict(
                line.split("=", 1)
                for line in output.read_text(encoding="utf-8").splitlines()
                if "=" in line
            )
        desktop = json.loads(outputs["desktop_matrix"])["include"]
        fallback = json.loads(outputs["desktop_fallback_matrix"])["include"]
        self.assertIn(("macos-arm64", "macos-latest"), {(e["platform"], e["os"]) for e in desktop})
        arm_fallbacks = [e for e in fallback if e["platform"] == "macos-arm64"]
        self.assertEqual(len(arm_fallbacks), 1)
        self.assertEqual(arm_fallbacks[0]["os"], "ubuntu-24.04")

    def test_cross_path_replaces_tauri_action_only_for_darwin_on_linux(self):
        self.assertIn("bash release-wrapper/scripts/setup-macos-cross.sh", WORKFLOW)
        self.assertIn("--no-bundle --runner cargo-zigbuild", WORKFLOW)
        self.assertIn("bundle-macos-cross.py", WORKFLOW)
        self.assertIn(
            "if: steps.need.outputs.run == 'true' && !(runner.os == 'Linux' && endsWith(matrix.target, '-apple-darwin'))",
            WORKFLOW,
        )
        self.assertIn('tauri signer sign "${archive}"', WORKFLOW)
        self.assertIn("FanqieNovelDownloader-tauri-darwin-${arch}.app.tar.gz", WORKFLOW)

    def test_finalizers_accept_native_failure_covered_by_fallback(self):
        # GitHub may cancel a macOS matrix leg after 15m waiting for a runner
        # even when desktop-fallback succeeds and fills the gap. Rely on
        # desktop-fallback == 'success' directly (finalizers audit every
        # selected platform's assets), and require desktop success/skipped only
        # when desktop-fallback itself was skipped.
        accepted = (
            "(needs.desktop-fallback.result == 'success' || "
            "((needs.desktop.result == 'success' || needs.desktop.result == 'skipped') && "
            "needs.desktop-fallback.result == 'skipped')) &&"
        )
        self.assertEqual(WORKFLOW.count(accepted), 2)
        self.assertNotIn(
            "\n      (needs.desktop.result == 'success' || needs.desktop.result == 'skipped') &&",
            WORKFLOW,
        )

    def test_fallback_and_finalizer_conditions(self):
        # Extract the folded `if: >-` expression directly with stdlib so CI
        # does not depend on PyYAML.
        def job_if(job_name):
            section = WORKFLOW.split(f"\n  {job_name}:\n", 1)[1].split(
                "\n    permissions:\n", 1
            )[0]
            block = section.split("    if: >-\n", 1)[1]
            return " ".join(line.strip() for line in block.splitlines() if line.strip())

        def eval_if(expr, ctx, cancelled):
            py_expr = (
                expr.replace("always()", "True")
                .replace("!cancelled()", str(not cancelled))
                .replace("&&", " and ")
                .replace("||", " or ")
                .replace(" true", " True")
                .replace(" false", " False")
            )
            return bool(eval(py_expr, {"__builtins__": {}}, ctx))

        class Dot(dict):
            def __getattr__(self, name):
                return self[name]

        def eval_job_if(
            job_name, desktop="success", fallback="skipped", *,
            ios_enabled="true", ready="true", backup="", verify="success", cancelled=False,
        ):
            expr = (
                job_if(job_name)
                .replace("release-bootstrap", "release_bootstrap")
                .replace("desktop-fallback", "desktop_fallback")
                .replace("ios-fallback", "ios_fallback")
            )
            ctx = {
                "inputs": Dot(
                    publish_release=True,
                    publish_unsigned_prerelease=False,
                    publish_unsigned_release=True,
                ),
                "needs": Dot(
                    prepare=Dot(
                        result="success",
                        outputs=Dot(
                            unsigned_mode=str(job_name == "finalize-unsigned-release").lower(),
                            ios_enabled=ios_enabled,
                        ),
                    ),
                    verify=Dot(result=verify),
                    release_bootstrap=Dot(result="success"),
                    desktop=Dot(result=desktop),
                    desktop_fallback=Dot(result=fallback),
                    android=Dot(result="success"),
                    # No result field: scheduling failures must not require a
                    # particular GitHub conclusion to reach the backup runner.
                    ios=Dot(outputs=Dot(ready=ready)),
                    ios_fallback=Dot(outputs=Dot(ready=backup)),
                ),
            }
            return eval_if(expr, ctx, cancelled)

        expected = {
            ("success", "success"): True,
            ("success", "skipped"): True,
            ("skipped", "skipped"): True,
            ("skipped", "success"): True,
            ("failure", "success"): True,
            ("cancelled", "success"): True,
            ("failure", "skipped"): False,
            ("cancelled", "skipped"): False,
            ("success", "failure"): False,
            ("failure", "failure"): False,
            ("cancelled", "cancelled"): False,
        }
        for (desktop, fallback), want in expected.items():
            self.assertEqual(
                eval_job_if("finalize", desktop, fallback),
                want,
                f"finalize desktop={desktop} fallback={fallback}",
            )
            self.assertEqual(
                eval_job_if("finalize-unsigned-release", desktop, fallback),
                want,
                f"finalize-unsigned-release desktop={desktop} fallback={fallback}",
            )

        for inputs, run_backup, publish in (
            ({}, False, True),
            ({"ready": ""}, True, False),
            ({"ready": "", "backup": "true"}, True, True),
            ({"ready": "", "ios_enabled": "false"}, False, True),
            ({"ready": "", "ios_enabled": ""}, False, False),
            ({"ready": "", "verify": "failure"}, False, False),
            ({"verify": "failure"}, False, False),
            ({"ready": "", "cancelled": True}, False, False),
            ({"cancelled": True}, False, False),
        ):
            with self.subTest(**inputs):
                self.assertEqual(eval_job_if("ios-fallback", **inputs), run_backup)
                for job in ("finalize", "finalize-unsigned-release"):
                    self.assertEqual(eval_job_if(job, **inputs), publish, job)

    def test_ios_ready_requires_collection_and_any_requested_upload(self):
        for job in ("ios", "ios-fallback"):
            section = WORKFLOW.split(f"\n  {job}:\n", 1)[1]
            section = re.split(r"\n  [a-z][a-z0-9-]*:\n", section, maxsplit=1)[0]
            self.assertIn("ready: ${{ steps.ios_done.outputs.ready }}", section)
            collect = section.index("- name: Collect iOS IPA")
            upload = section.index('release-assets.py" upload')
            self.assertLess(collect, upload)
            self.assertLess(upload, section.index("id: ios_done"))
            self.assertIn('id: ios_done\n        run: echo "ready=true" >> "${GITHUB_OUTPUT}"', section)

    @unittest.skipUnless(shutil.which("shasum") and shutil.which("bash"), "requires bash and shasum")
    def test_ios_checksum_uses_published_filename(self):
        steps = WORKFLOW.split("      - name: Collect iOS IPA\n")[1:]
        self.assertEqual(len(steps), 2)
        for step in steps:
            script = step.split("        run: |\n", 1)[1].split("\n      - name:", 1)[0]
            with tempfile.TemporaryDirectory() as tmp:
                src = Path(tmp) / "src-tauri/gen/apple/Fanqie Novel Downloader.ipa"
                src.parent.mkdir(parents=True)
                src.write_bytes(b"sample")
                subprocess.run(
                    ["bash", "-eo", "pipefail", "-c", textwrap.dedent(script)],
                    cwd=tmp, check=True, env={**os.environ, "RELEASE_VERSION": "1.2.3"},
                )
                out = Path(tmp) / "dist/ios"
                ipa = out / "FanqieNovelDownloader-1.2.3-Fanqie.Novel.Downloader.ipa"
                self.assertEqual(ipa.read_bytes(), src.read_bytes())
                subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS-ios.txt"], cwd=out, check=True)

    def test_signed_macos_release_never_uses_cross_build(self):
        self.assertIn("Refuse signed macOS builds on Linux", WORKFLOW)

    def test_zip_without_ditto_keeps_unix_modes(self):
        self.assertEqual(WORKFLOW.count('if shutil.which("ditto"):'), 2)
        self.assertIn("info.external_attr = (path.lstat().st_mode & 0xFFFF) << 16", WORKFLOW)

    def test_setup_downloads_are_pinned_and_checked(self):
        self.assertIn("sha256sum --check", SETUP)
        for name in ("ZIG_SHA256", "CARGO_ZIGBUILD_SHA256", "RCODESIGN_SHA256", "MACOS_SDK_SHA256"):
            self.assertRegex(SETUP, name + r'="[0-9a-f]{64}"')
        self.assertIn('ZIG_VERSION="0.13.0"', SETUP)
        self.assertRegex(SETUP, r'LIBDMG_COMMIT="[0-9a-f]{40}"')


class BundleMacosCrossTest(unittest.TestCase):
    def write(self, directory, data):
        path = Path(directory) / "fanqie-desktop"
        path.write_bytes(data)
        return path

    def test_accepts_arm64_binary_linking_only_system_libraries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, fake_macho(0x0100000C, SYSTEM_LIBS))
            info = bundle.check_binary(path, "aarch64-apple-darwin", "10.13")
            self.assertEqual(info["minos"], (11, 0))

    def test_rejects_wrong_architecture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, fake_macho(0x01000007, SYSTEM_LIBS))
            with self.assertRaises(bundle.BundleError):
                bundle.check_binary(path, "aarch64-apple-darwin", "10.13")

    def test_rejects_non_system_library_and_missing_webkit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, fake_macho(0x0100000C, SYSTEM_LIBS + ["/opt/homebrew/lib/libfoo.dylib"]))
            with self.assertRaises(bundle.BundleError):
                bundle.check_binary(path, "aarch64-apple-darwin", "10.13")
            path = self.write(tmp, fake_macho(0x0100000C, SYSTEM_LIBS[1:]))
            with self.assertRaises(bundle.BundleError):
                bundle.check_binary(path, "aarch64-apple-darwin", "10.13")

    def test_rejects_newer_minimum_macos_than_configured(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, fake_macho(0x01000007, SYSTEM_LIBS, minos=(14, 0)))
            with self.assertRaises(bundle.BundleError):
                bundle.check_binary(path, "x86_64-apple-darwin", "10.13")

    def test_app_layout_matches_native_tauri_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            tauri_dir = tmp / "src-tauri"
            (tauri_dir / "icons").mkdir(parents=True)
            (tauri_dir / "icons" / "icon.icns").write_bytes(b"icns")
            (tauri_dir / "licenses").mkdir()
            (tauri_dir / "licenses" / "L.html").write_text("x")
            config = {
                "productName": "Fanqie Novel Downloader",
                "identifier": "com.example.app",
                "bundle": {
                    "icon": ["icons/icon.png", "icons/icon.icns"],
                    "resources": {"licenses/L.html": "THIRD_PARTY_LICENSES.html"},
                    "copyright": "C",
                },
            }
            binary = self.write(tmp, fake_macho(0x0100000C, SYSTEM_LIBS))
            app = bundle.build_app(config, tauri_dir, binary, "2026.1.1-0000", tmp / "out")
            contents = app / "Contents"
            self.assertEqual(app.name, "Fanqie Novel Downloader.app")
            self.assertEqual((contents / "MacOS" / "fanqie-desktop").stat().st_mode & 0o777, 0o755)
            self.assertTrue((contents / "Resources" / "icon.icns").is_file())
            self.assertTrue((contents / "Resources" / "THIRD_PARTY_LICENSES.html").is_file())
            plist = plistlib.loads((contents / "Info.plist").read_bytes())
            self.assertEqual(plist["CFBundleExecutable"], "fanqie-desktop")
            self.assertEqual(plist["CFBundleIdentifier"], "com.example.app")
            self.assertEqual(plist["CFBundleShortVersionString"], "2026.1.1-0000")
            self.assertEqual(plist["LSMinimumSystemVersion"], "10.13")
            self.assertEqual(plist["NSHumanReadableCopyright"], "C")
            archive = bundle.make_updater_archive(app)
            import tarfile

            with tarfile.open(archive) as tar:
                names = tar.getnames()
                exe = tar.getmember("Fanqie Novel Downloader.app/Contents/MacOS/fanqie-desktop")
            self.assertEqual(names[0], "Fanqie Novel Downloader.app")
            self.assertEqual(exe.mode & 0o777, 0o755)


if __name__ == "__main__":
    unittest.main()
