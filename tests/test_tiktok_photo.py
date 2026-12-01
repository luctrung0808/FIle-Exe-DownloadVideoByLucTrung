"""Unit tests for the 3-tier TikTok Photo Mode extractor and downloader."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from PIL import Image

from app.constants import (
    DESKTOP_USER_AGENT,
    LINK_KIND_TIKTOK_PHOTO,
    TIKTOK_FEED_API_URL,
    TIKTOK_MOBILE_USER_AGENT,
    TIKWM_API_URL,
)
from app.tiktok_photo import (
    TikTokPhotoInfo,
    clear_photo_cache,
    download_tiktok_photo_album,
    extract_tiktok_item_id,
    extract_tiktok_photo_info,
    normalize_tiktok_photo_url,
    parse_mobile_feed_json,
    sanitize_folder_name,
)
from app.url_detector import DetectedLink


def _make_image_bytes(fmt: str, color: tuple[int, int, int] = (220, 40, 40)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (32, 32), color=color)
    img.save(buf, format=fmt)
    return buf.getvalue()


class TestTikTokPhotoExtractor(unittest.TestCase):
    ITEM_ID = "7384920184729104897"
    PHOTO_URL = f"https://www.tiktok.com/@luctrung0808/photo/{ITEM_ID}"

    def setUp(self) -> None:
        clear_photo_cache()

    def tearDown(self) -> None:
        clear_photo_cache()

    def test_extract_item_id_and_short_url_normalization(self) -> None:
        self.assertEqual(extract_tiktok_item_id(self.PHOTO_URL), self.ITEM_ID)
        self.assertEqual(
            extract_tiktok_item_id(f"https://www.tiktok.com/@user/video/{self.ITEM_ID}?is_from_webapp=1"),
            self.ITEM_ID,
        )
        self.assertIsNone(extract_tiktok_item_id("https://www.tiktok.com/@user"))

        resolved_link = DetectedLink(url=self.PHOTO_URL, kind=LINK_KIND_TIKTOK_PHOTO)
        with patch("app.tiktok_photo.resolve_tiktok_short_url", return_value=resolved_link) as mock_res:
            norm_url, extracted_id = normalize_tiktok_photo_url("https://vt.tiktok.com/ZSNphoto123/")
            mock_res.assert_called_once()
            self.assertEqual(norm_url, self.PHOTO_URL)
            self.assertEqual(extracted_id, self.ITEM_ID)

    def test_tier1a_mobile_feed_success_and_headers(self) -> None:
        feed_json = {
            "aweme_list": [
                {
                    "aweme_id": self.ITEM_ID,
                    "desc": "Bộ ảnh hoàng hôn Phú Quốc #phuquoc",
                    "author": {"unique_id": "luctrung0808", "nickname": "LucTrung"},
                    "image_post_info": {
                        "images": [
                            {
                                "display_image": {
                                    "url_list": [
                                        "https://p16.tiktokcdn.com/img1.webp",
                                        "https://p16.tiktokcdn.com/img1.jpeg",
                                    ]
                                }
                            },
                            {
                                "display_image": {
                                    "url_list": ["https://p16.tiktokcdn.com/img2.jpg"]
                                }
                            },
                        ]
                    },
                    "music": {
                        "play_url": {
                            "url_list": ["https://sf16.tiktokcdn.com/audio_bg.mp3"]
                        }
                    },
                }
            ]
        }

        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = feed_json

        with patch("app.tiktok_photo.requests.get", return_value=mock_resp) as mock_get:
            info = extract_tiktok_photo_info(self.PHOTO_URL, use_cache=False)

        mock_get.assert_called_once()
        call_args, call_kwargs = mock_get.call_args
        self.assertEqual(call_args[0], TIKTOK_FEED_API_URL)
        self.assertEqual(call_kwargs["params"], {"aweme_id": self.ITEM_ID})
        self.assertEqual(call_kwargs["headers"]["User-Agent"], TIKTOK_MOBILE_USER_AGENT)

        self.assertEqual(info.source_tier, "tier1_mobile_feed")
        self.assertEqual(info.title, "Bộ ảnh hoàng hôn Phú Quốc #phuquoc")
        self.assertEqual(info.author, "luctrung0808")
        self.assertEqual(
            info.image_urls,
            [
                "https://p16.tiktokcdn.com/img1.jpeg",
                "https://p16.tiktokcdn.com/img2.jpg",
            ],
        )
        self.assertEqual(info.audio_url, "https://sf16.tiktokcdn.com/audio_bg.mp3")
        self.assertEqual(
            info.format_display_title(),
            "@luctrung0808 • Bộ ảnh hoàng hôn Phú Quốc #phuquoc (2 ảnh)",
        )

    def test_tier1a_rejects_mismatched_aweme_id(self) -> None:
        wrong_payload = {
            "aweme_list": [
                {
                    "aweme_id": "9999999999999999999",
                    "desc": "Random FYP post",
                    "image_post_info": {
                        "images": [
                            {"display_image": {"url_list": ["https://cdn.example/x.jpg"]}}
                        ]
                    },
                }
            ]
        }
        self.assertIsNone(parse_mobile_feed_json(wrong_payload, self.PHOTO_URL, item_id=self.ITEM_ID))

    def test_tier1b_embed_v2_fallback(self) -> None:
        embed_payload = {
            "__DEFAULT_SCOPE__": {
                "webapp.video-detail": {
                    "itemInfo": {
                        "itemStruct": {
                            "id": self.ITEM_ID,
                            "desc": "Ảnh du lịch Đà Nẵng",
                            "author": {"uniqueId": "danang_vlog"},
                            "imagePost": {
                                "images": [
                                    {"imageURL": {"urlList": ["https://cdn.tiktok/e1.jpeg"]}},
                                    {"imageURL": {"urlList": ["https://cdn.tiktok/e2.jpeg"]}},
                                    {"imageURL": {"urlList": ["https://cdn.tiktok/e3.jpeg"]}},
                                ]
                            },
                            "music": {"playUrl": "https://cdn.tiktok/embed_music.mp3"},
                        }
                    }
                }
            }
        }
        embed_html = (
            '<html><script id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'
            + json.dumps(embed_payload)
            + "</script></html>"
        )

        mock_feed_blocked = MagicMock(status_code=403)
        mock_embed_resp = MagicMock(status_code=200, text=embed_html)
        mock_session = MagicMock()
        mock_session.get.return_value = mock_embed_resp

        with (
            patch("app.tiktok_photo.requests.get", return_value=mock_feed_blocked),
            patch("app.tiktok_photo._build_session", return_value=mock_session),
        ):
            info = extract_tiktok_photo_info(self.PHOTO_URL, use_cache=False)

        self.assertEqual(info.source_tier, "tier1_embed")
        self.assertEqual(info.title, "Ảnh du lịch Đà Nẵng")
        self.assertEqual(info.author, "danang_vlog")
        self.assertEqual(len(info.image_urls), 3)
        self.assertEqual(info.audio_url, "https://cdn.tiktok/embed_music.mp3")

    def test_tier2_ytdlp_normalized_video_url_fallback(self) -> None:
        ytdlp_result = {
            "id": self.ITEM_ID,
            "title": "Slideshow từ yt-dlp",
            "uploader_id": "creator_vn",
            "entries": [
                {"url": "https://cdn.tiktok/slide_01.jpg", "ext": "jpg"},
                {
                    "thumbnails": [
                        {"url": "https://cdn.tiktok/slide_02_small.jpg", "width": 200, "height": 200},
                        {"url": "https://cdn.tiktok/slide_02_hd.jpeg", "width": 1080, "height": 1920},
                    ]
                },
            ],
            "formats": [
                {"url": "https://cdn.tiktok/track.m4a", "acodec": "mp4a", "vcodec": "none"}
            ],
        }

        mock_ydl_instance = MagicMock()
        mock_ydl_instance.__enter__.return_value = mock_ydl_instance
        mock_ydl_instance.extract_info.return_value = ytdlp_result

        with tempfile.TemporaryDirectory() as tmp:
            cookie_file = Path(tmp) / "cookies.txt"
            cookie_file.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")

            with (
                patch("app.tiktok_photo._extract_tier1_mobile_feed", return_value=None),
                patch("app.tiktok_photo._extract_tier1_embed_v2", return_value=None),
                patch("app.tiktok_photo.yt_dlp.YoutubeDL", return_value=mock_ydl_instance) as mock_ydl_cls,
            ):
                info = extract_tiktok_photo_info(
                    self.PHOTO_URL, cookies_file=str(cookie_file), use_cache=False
                )

        # Verify Tier 2 normalized /photo/<id> -> https://www.tiktok.com/@i/video/<id> and passed cookiefile
        ydl_opts = mock_ydl_cls.call_args[0][0]
        self.assertEqual(ydl_opts["cookiefile"], str(cookie_file))
        mock_ydl_instance.extract_info.assert_called_once_with(
            f"https://www.tiktok.com/@i/video/{self.ITEM_ID}", download=False
        )
        self.assertEqual(info.source_tier, "tier2_ytdlp")
        self.assertEqual(info.title, "Slideshow từ yt-dlp")
        self.assertEqual(info.author, "creator_vn")
        self.assertEqual(
            info.image_urls,
            [
                "https://cdn.tiktok/slide_01.jpg",
                "https://cdn.tiktok/slide_02_hd.jpeg",
            ],
        )
        self.assertEqual(info.audio_url, "https://cdn.tiktok/track.m4a")

    def test_tier3_tikwm_api_fallback(self) -> None:
        tikwm_payload = {
            "code": 0,
            "msg": "success",
            "data": {
                "id": self.ITEM_ID,
                "title": "Outfit mùa thu Hà Nội",
                "author": {"unique_id": "hanoi_style", "nickname": "HN Style"},
                "images": [
                    "https://p16-sign.tiktokcdn.com/photo1.jpeg",
                    "https://p16-sign.tiktokcdn.com/photo2.jpeg",
                    "https://p16-sign.tiktokcdn.com/photo3.jpeg",
                ],
                "music": "https://sf16.tiktokcdn.com/hanoi_bgm.mp3",
            },
        }
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = tikwm_payload

        with (
            patch("app.tiktok_photo._extract_tier1_mobile_feed", return_value=None),
            patch("app.tiktok_photo._extract_tier1_embed_v2", return_value=None),
            patch("app.tiktok_photo._extract_tier2_ytdlp", return_value=None),
            patch("app.tiktok_photo.requests.get", return_value=mock_resp) as mock_get,
        ):
            info = extract_tiktok_photo_info(self.PHOTO_URL, use_cache=False)

        mock_get.assert_called_once()
        call_args, call_kwargs = mock_get.call_args
        self.assertEqual(call_args[0], TIKWM_API_URL)
        self.assertEqual(call_kwargs["params"]["url"], self.PHOTO_URL)
        self.assertEqual(call_kwargs["timeout"], 10.0)

        self.assertEqual(info.source_tier, "tier3_tikwm")
        self.assertEqual(info.title, "Outfit mùa thu Hà Nội")
        self.assertEqual(info.author, "hanoi_style")
        self.assertEqual(len(info.image_urls), 3)
        self.assertEqual(info.audio_url, "https://sf16.tiktokcdn.com/hanoi_bgm.mp3")

    def test_all_three_tiers_fail_raises_clear_error(self) -> None:
        with (
            patch("app.tiktok_photo._extract_tier1_mobile_feed", return_value=None),
            patch("app.tiktok_photo._extract_tier1_embed_v2", return_value=None),
            patch("app.tiktok_photo._extract_tier2_ytdlp", return_value=None),
            patch("app.tiktok_photo._extract_tier3_tikwm", return_value=None),
        ):
            with self.assertRaises(ValueError) as ctx:
                extract_tiktok_photo_info(self.PHOTO_URL, use_cache=False)
            self.assertIn("Không thể bóc tách danh sách ảnh", str(ctx.exception))

    def test_download_album_converts_webp_to_jpg_and_sends_cdn_headers(self) -> None:
        webp_bytes = _make_image_bytes("WEBP", color=(30, 140, 220))
        jpeg_bytes = _make_image_bytes("JPEG", color=(220, 50, 50))
        fake_mp3_bytes = b"ID3\x03\x00\x00\x00\x00\x00\x00" + (b"\x00" * 64)

        captured_headers: list[dict[str, str]] = []

        def fake_session_get(url: str, headers=None, timeout=20):
            if headers:
                captured_headers.append(dict(headers))
            resp = MagicMock(status_code=200)
            resp.raise_for_status = MagicMock()
            if "img1" in url:
                resp.content = webp_bytes
            elif "img2" in url:
                resp.content = jpeg_bytes
            else:
                resp.content = fake_mp3_bytes
            return resp

        def fake_build_session(*args, **kwargs):
            sess = MagicMock()
            sess.get.side_effect = fake_session_get
            return sess

        info = TikTokPhotoInfo(
            url=self.PHOTO_URL,
            title='Album: "Đà Lạt" / 2026?',
            author="luctrung0808",
            image_urls=[
                "https://p16.tiktokcdn.com/img1.webp",
                "https://p16.tiktokcdn.com/img2.jpg",
            ],
            audio_url="https://sf16.tiktokcdn.com/bgm.mp3",
            post_id=self.ITEM_ID,
            source_tier="tier3_tikwm",
        )

        with tempfile.TemporaryDirectory() as tmp:
            with (
                patch("app.tiktok_photo._build_session", side_effect=fake_build_session),
                patch("app.tiktok_photo.get_ffmpeg_path", return_value=None),
            ):
                album_dir, count = download_tiktok_photo_album(
                    info, output_dir=tmp, include_audio=True
                )

            self.assertEqual(count, 2)
            album_path = Path(album_dir)
            self.assertEqual(album_path.name, sanitize_folder_name(info.title))

            file_01 = album_path / "01.jpg"
            file_02 = album_path / "02.jpg"
            audio_file = album_path / "audio.mp3"
            self.assertTrue(file_01.is_file())
            self.assertTrue(file_02.is_file())
            self.assertTrue(audio_file.is_file())

            with Image.open(file_01) as im1:
                self.assertEqual(im1.format, "JPEG")
            with Image.open(file_02) as im2:
                self.assertEqual(im2.format, "JPEG")

        self.assertGreaterEqual(len(captured_headers), 2)
        for hdr in captured_headers:
            self.assertEqual(hdr.get("Referer"), "https://www.tiktok.com/")
            self.assertEqual(hdr.get("User-Agent"), DESKTOP_USER_AGENT)

    def test_floating_popup_displays_real_caption_and_author(self) -> None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtWidgets import QApplication
        from app.floating_popup import FloatingPopup

        app = QApplication.instance() or QApplication([])
        popup = FloatingPopup()
        info = TikTokPhotoInfo(
            url=self.PHOTO_URL,
            title="Hoàng hôn biển Nha Trang",
            author="luctrung0808",
            image_urls=["https://cdn/1.jpg", "https://cdn/2.jpg", "https://cdn/3.jpg"],
            audio_url=None,
            post_id=self.ITEM_ID,
            source_tier="tier3_tikwm",
        )
        popup.show_link(self.PHOTO_URL, "TikTok Ảnh", is_photo=True)
        popup.set_title(self.PHOTO_URL, info.format_display_title())
        self.assertEqual(
            popup._title_label.text(),
            "@luctrung0808 • Hoàng hôn biển Nha Trang (3 ảnh)",
        )
        popup.dismiss()
        app.processEvents()


if __name__ == "__main__":
    unittest.main()
