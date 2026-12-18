import importlib.util
import io
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location("scan_public", Path(__file__).resolve().parents[1] / "scripts/scan_public.py")
SCAN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCAN)


class PublicScanTests(unittest.TestCase):
    def test_lab5_build_files_are_scanned_as_text_only_at_reviewed_paths(self):
        for name in ("lab5/code/Dockerfile", "lab5/code/.dockerignore", "lab5/code/app/schema.sql"):
            with self.subTest(name=name):
                self.assertEqual(SCAN.scan_content(name, b"plain text"), [])
                self.assertIn("binary-content", SCAN.scan_content(name, b"\x00"))
                self.assertIn("credential-assignment", SCAN.scan_content(name, b"pass" + b"word=" + b"x"*16))
        self.assertIn("unreviewed-file-type", SCAN.scan_content("lab5/code/app/dump.sql", b"data"))

    def test_public_content(self):
        self.assertEqual(SCAN.scan_content("requirements.md", "没有凭据的需求框架".encode()), [])

    def test_cpp_sources_and_fixed_uml_locations(self):
        self.assertEqual(SCAN.scan_content("lab3/code/src/main.cpp", b"int main() { return 0; }"), [])
        self.assertEqual(SCAN.scan_content("lab3/code/.clang-format", b"BasedOnStyle: Google"), [])
        self.assertIn("github-token", SCAN.scan_content("lab3/code/include/config.h",
                      ("gh" + "p_" + "D" * 36).encode()))

    def test_github_credential(self):
        candidate = "gh" + "p_" + "A" * 36
        self.assertIn("github-token", SCAN.scan_text(candidate))

    def test_api_credential(self):
        candidate = "sk-" + "proj-" + "a" * 48
        self.assertIn("api-secret-token", SCAN.scan_text(candidate))

    def test_password_assignment(self):
        candidate = "pass" + 'word = "' + "a" * 16 + '"'
        self.assertIn("credential-assignment", SCAN.scan_text(candidate))

    def test_placeholder_allowed(self):
        self.assertEqual(SCAN.scan_text("api_" + 'key = "YOUR_VALUE_HERE"'), [])

    def test_url_credential(self):
        candidate = "https://" + "account:" + "value@" + "example.test"
        self.assertIn("credential-in-url", SCAN.scan_text(candidate))

    def test_private_input_blocked(self):
        self.assertIn("private-or-raw-file", SCAN.scan_content("private/interview.txt", b"private"))
        self.assertIn("private-or-raw-file", SCAN.scan_content("detail.htm", b"page"))

    def test_binary_and_broken_pdf(self):
        self.assertIn("unreviewed-file-type", SCAN.scan_content("data.bin", b"\x00"))
        self.assertIn("unreadable-pdf", SCAN.scan_content("report.pdf", b"invalid"))

    def test_pdf_metadata_secret(self):
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        writer.add_metadata({"/Subject": "gh" + "p_" + "B" * 36})
        output = io.BytesIO()
        writer.write(output)
        self.assertIn("github-token", SCAN.scan_content("report.pdf", output.getvalue()))

    def test_pdf_attachment_blocked(self):
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        writer.add_attachment("raw.txt", b"raw input")
        output = io.BytesIO()
        writer.write(output)
        self.assertIn("pdf-attachment", SCAN.scan_content("report.pdf", output.getvalue()))

    def test_png_metadata_and_location(self):
        from PIL import Image, PngImagePlugin
        clean = io.BytesIO()
        Image.new("RGB", (20, 20), "white").save(clean, format="PNG")
        self.assertEqual(SCAN.scan_content("lab2/UI/UI01.png", clean.getvalue()), [])
        self.assertIn("unreviewed-image-location", SCAN.scan_content("other.png", clean.getvalue()))
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("Comment", "gh" + "p_" + "C" * 36)
        embedded = io.BytesIO()
        Image.new("RGB", (20, 20)).save(embedded, format="PNG", pnginfo=metadata)
        self.assertIn("github-token", SCAN.scan_content("lab2/UI/UI01.png", embedded.getvalue()))
        self.assertIn("unreadable-png", SCAN.scan_content("lab2/UI/UI01.png", b"invalid"))


if __name__ == "__main__":
    unittest.main()
