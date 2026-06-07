from io import BytesIO

from PIL import Image, ImageEnhance, ImageFilter, ImageOps


def _reduce_vertical_banding(image: Image.Image) -> Image.Image:
    grayscale = ImageOps.grayscale(image)
    width, height = grayscale.size
    if width < 8 or height < 8:
        return image

    pixels = grayscale.load()
    column_averages = []
    for x in range(width):
        column_total = 0
        for y in range(height):
            column_total += pixels[x, y]
        column_averages.append(column_total / height)

    global_average = sum(column_averages) / width
    radius = max(3, width // 32)
    corrected = image.copy()
    corrected_pixels = corrected.load()

    for x in range(width):
        left = max(0, x - radius)
        right = min(width, x + radius + 1)
        local_average = sum(column_averages[left:right]) / (right - left)
        if local_average <= 0:
            continue

        correction = max(0.88, min(1.12, global_average / local_average))
        if abs(correction - 1) < 0.025:
            continue

        for y in range(height):
            red, green, blue = corrected_pixels[x, y]
            corrected_pixels[x, y] = (
                max(0, min(255, round(red * correction))),
                max(0, min(255, round(green * correction))),
                max(0, min(255, round(blue * correction))),
            )

    return corrected


def process_camera_image(
    image_data: bytes,
    mirror: bool = True,
    upscale: int = 2,
    sharpen: bool = True,
    deband: bool = True,
) -> bytes:
    with Image.open(BytesIO(image_data)) as source:
        image = source.convert("RGB")

    if mirror:
        image = ImageOps.mirror(image)

    if deband:
        image = _reduce_vertical_banding(image)

    image = ImageOps.autocontrast(image, cutoff=1)
    image = image.filter(ImageFilter.MedianFilter(size=3))

    if upscale > 1:
        image = image.resize(
            (image.width * upscale, image.height * upscale),
            Image.Resampling.LANCZOS,
        )

    if sharpen:
        image = ImageEnhance.Sharpness(image).enhance(1.45)

    output = BytesIO()
    image.save(output, format="JPEG", quality=90, optimize=True)
    return output.getvalue()
