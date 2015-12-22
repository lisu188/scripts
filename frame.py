from PIL import Image


def merge(imgpath, markpath):
    img = Image.open(imgpath)
    wmark = Image.open(markpath).resize(img.size, Image.ANTIALIAS)
    ia, wa = None, None
    if len(img.getbands()) == 4:
        ir, ig, ib, ia = img.split()
        img = Image.merge('RGB', (ir, ig, ib))
    if len(wmark.getbands()) == 4:
        wa = wmark.split()[-1]

    img.paste(wmark, (0, 0), wmark)
    if ia:
        if wa:
            ia = max_alpha(wa, ia)
        img.putalpha(ia)
    return img


if __name__ == "__main__":
    merge("x.jpg", "frame.png").show()
