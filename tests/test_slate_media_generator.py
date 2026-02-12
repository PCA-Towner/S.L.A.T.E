# test_slate_media_generator.py

import pytest
from pathlib import Path
from PIL import Image
from slate.slate_media_generator import SlateMediaGenerator

@pytest.fixture
def generator():
    return SlateMediaGenerator(output_dir=Path("test_output"))

def test_ensure_dirs(generator):
    generator._ensure_dirs()
    assert (generator.output_dir / "hero").is_dir()
    assert (generator.output_dir / "demos").is_dir()
    assert (generator.output_dir / "micro").is_dir()
    assert (generator.output_dir / "status").is_dir()

def test_load_tokens(generator):
    tokens = generator._load_tokens()
    assert isinstance(tokens, dict)
    assert "tokens" in tokens

def test_create_base_image(generator):
    img = generator._create_base_image(100, 200)
    assert isinstance(img, Image.Image)
    assert img.size == (100, 200)

def test_generate_micro_gear_spin(generator):
    gif_path = generator.generate_micro_gear_spin()
    assert gif_path.is_file()
    assert gif_path.suffix.lower() == ".gif"