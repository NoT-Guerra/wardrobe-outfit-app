from PIL import Image, ImageDraw

from app.background import crop_to_content, flood_fill_background
from app.colors import dominant_color, harmony, make_color


def test_color_names():
    assert make_color(20, 20, 20).name == "black"
    assert make_color(250, 250, 250).name == "white"
    assert make_color(128, 128, 128).name == "grey"
    assert make_color(25, 35, 70).name == "navy"
    assert make_color(200, 30, 30).name == "red"
    assert make_color(40, 160, 60).name == "green"
    assert make_color(225, 205, 170).name == "beige"


def test_harmony_rules():
    navy, red, green = make_color(25, 35, 70), make_color(200, 30, 30), make_color(30, 180, 60)
    blue, orange = make_color(30, 80, 220), make_color(230, 120, 20)
    assert harmony(navy, red) == (1.0, "neutral")
    assert harmony(blue, orange)[1] == "complementary"
    assert harmony(red, red)[1] == "tone on tone"
    assert harmony(red, green)[0] < harmony(blue, orange)[0]


def test_dominant_color_ignores_white_background():
    img = Image.new("RGB", (100, 100), "white")
    ImageDraw.Draw(img).rectangle((30, 30, 70, 70), fill=(200, 30, 30))
    assert dominant_color(img).name == "red"


def test_flood_fill_keeps_white_details_inside_the_garment():
    img = Image.new("RGB", (60, 60), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 50, 50), fill=(20, 20, 120))
    d.rectangle((25, 25, 35, 35), fill="white")  # a white logo on the shirt
    out = flood_fill_background(img)
    assert out.getpixel((0, 0))[3] == 0          # background transparent
    assert out.getpixel((30, 30))[3] == 255      # enclosed white logo kept
    assert crop_to_content(out, margin=0).size == (41, 41)
