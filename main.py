import pdfplumber
import fitz
import os
import io
import argparse
from PIL import Image


def parse_pages(pages_str, total_pages):
    if not pages_str:
        return list(range(total_pages))
    pages = set()
    for part in pages_str.split(","):
        if "-" in part:
            start, end = part.split("-")
            pages.update(range(int(start) - 1, int(end)))
        else:
            pages.add(int(part) - 1)
    return sorted([p for p in pages if 0 <= p < total_pages])


def remove_letters(text):
    return "".join([c for c in text if not c.isalpha()])


def sanitize_filename(text):
    text = text.replace("\n", "").strip()
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        text = text.replace(char, "")
    text = " ".join(text.split())
    return text


def resize_image(image):
    max_size = int(max(image.width, image.height) * 0.7)
    if image.width > max_size or image.height > max_size:
        if image.width > image.height:
            aspect_ratio = image.height / image.width
            new_width = max_size
            new_height = int(max_size * aspect_ratio)
        else:
            aspect_ratio = image.width / image.height
            new_height = max_size
            new_width = int(max_size * aspect_ratio)
        try:
            resample = Image.Resampling.BICUBIC
        except AttributeError:
            resample = getattr(Image, "BICUBIC", getattr(Image, "NEAREST", 0))
        image = image.resize((new_width, new_height), resample)
    return image


def save_images_from_page(
    document,
    page_number,
    product_reference,
    output_dir,
    image_format,
    image_quality,
    min_size,
):
    saved_images = []
    pagina = document.load_page(page_number)
    imagens = pagina.get_images(full=True)

    for img_index, img in enumerate(imagens):
        xref = img[0]
        base_image = document.extract_image(xref)
        image_bytes = base_image["image"]

        image = Image.open(io.BytesIO(image_bytes))
        if image.width < min_size or image.height < min_size:
            continue

        image = resize_image(image)

        safe_reference = sanitize_filename(product_reference)
        image_filename = os.path.join(
            output_dir,
            f"{safe_reference}_{page_number + 1}_{img_index + 1}.{image_format}",
        )
        if image_format.lower() == "png" and image.mode != "RGB":
            image = image.convert("RGB")
        image.save(image_filename, image_format, quality=image_quality)

        saved_images.append(image_filename)

    return saved_images


def main():
    parser = argparse.ArgumentParser(
        description="The PDF Image Extractor is a Python script designed to process PDF files, specifically extracting and saving images embedded within the pages of the document. Besides the image extraction, it also prints out the textual content of the pages."
    )
    parser.add_argument("input_file")
    parser.add_argument("output_dir")
    parser.add_argument("img_format")
    parser.add_argument("img_quality")
    parser.add_argument(
        "--min_size",
        type=int,
        default=500,
        help="Minimum width/height for images to extract (default: 500)",
    )
    parser.add_argument(
        "--pages",
        type=str,
        default=None,
        help="Comma-separated list or range of page numbers to process, e.g. 1,3,5 or 2-4 (default: all)",
    )
    args = parser.parse_args()

    pdf_path = args.input_file
    output_dir = args.output_dir
    image_format = args.img_format
    image_quality = int(args.img_quality)
    min_size = args.min_size

    if not os.path.isfile(pdf_path):
        print(f"Error: Input PDF file '{pdf_path}' does not exist.")
        exit(1)

    if not os.path.exists(output_dir):
        try:
            os.makedirs(output_dir)
            print(f"Created output directory: {output_dir}")
        except Exception as e:
            print(f"Failed to create output directory '{output_dir}': {e}")
            exit(1)

    document = fitz.open(pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        pages = pdf.pages
        page_indices = parse_pages(args.pages, len(pages))
        for index in page_indices:
            pagina = pages[index]
            texto = pagina.extract_text()
            print(f"Text on Page {index + 1}:")
            print(texto.strip())
            print("-" * 50)

            imagens = save_images_from_page(
                document,
                index,
                remove_letters(texto),
                output_dir,
                image_format,
                image_quality,
                min_size,
            )
            for img in imagens:
                print(f"Image Saved: {img}")
            print("=" * 50)

    document.close()


if __name__ == "__main__":
    main()
