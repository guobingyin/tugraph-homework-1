# -*- coding: utf-8 -*-
"""Export the movie-lab screenshots used by README/report.

- New captures are 1680x1003 Edge windows. Remove only the browser chrome (top 74 px).
- New query/build pages do not display an account name; only browser chrome is removed.
- Two deployment/login screenshots are the already-redacted captures of the same
  running Aliyun trial instance; no raw/credential-bearing screenshot is copied here.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
OLD = ROOT.parent / "tugraph_homework" / "docs" / "images"

# Already redacted captures of this same ECS/TuGraph environment.
REUSE = [
    ("fig03_ecs_running.png", "fig01_ecs_running.png"),
    ("fig01b_login_filled.png", "fig02_login.png"),
]

JOBS = [
    ("m05_model_completed.webp", "fig03_model.png"),
    ("m02_person_schema_form.webp", "fig04_person_schema.png"),
    ("m03_movie_schema_form.webp", "fig05_movie_schema.png"),
    ("m07_person_import_success.webp", "fig06_import_person.png"),
    ("m09_movie_import_success.webp", "fig07_import_movie.png"),
    ("m10_produce_mapping.webp", "fig08_import_produce_mapping.png"),
    ("m11_produce_import_success.webp", "fig09_import_produce.png"),
    ("m15_query_matrix_producers.webp", "fig10_query_matrix.png"),
    ("m16_crud_create.webp", "fig11_create_person.png"),
    ("m17_crud_read.webp", "fig12_read_person.png"),
    ("m18_crud_create_edge.webp", "fig13_create_edge.png"),
    ("m19_crud_update.webp", "fig14_update_person.png"),
    ("m20_read_after_update.webp", "fig15_read_after_update.png"),
    ("m21_crud_delete_edge.webp", "fig16_delete_edge.png"),
    ("m22_crud_delete_person.webp", "fig17_delete_person.png"),
    ("m23_verify_test_removed.webp", "fig18_delete_verified.png"),
    ("m26_agg_producer.webp", "fig19_aggregate_producers.png"),
    ("m28_agg_producer_bottom.webp", "fig20_aggregate_producers_more.png"),
    ("m29b_agg_rating_full.webp", "fig21_aggregate_rating.png"),
]

for src, dst in REUSE:
    b = (OLD / src).read_bytes()
    assert b.startswith(b"\x89PNG\r\n\x1a\n"), src
    (OUT / dst).write_bytes(b)
    im = Image.open(OUT / dst)
    print(f"reused {src} -> {dst} ({im.width}x{im.height}, {len(b)/1024:.0f} KB)")

for src, dst in JOBS:
    img = Image.open(RAW / src).convert("RGB")
    assert img.size == (1680, 1003), (src, img.size)
    cropped = img.crop((0, 74, img.width, 1002))
    out = OUT / dst
    cropped.save(out, format="PNG", optimize=True)
    print(f"{src} -> {dst} ({cropped.width}x{cropped.height}, {out.stat().st_size/1024:.0f} KB)")
