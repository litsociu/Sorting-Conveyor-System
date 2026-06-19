import qrcode

qr_data = {
    "BOX_01_STRAIGHT.png": "BOX_01_STRAIGHT",
    "BOX_02_SIDE.png": "BOX_02_SIDE",
}

for filename, data in qr_data.items():
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=16,
        border=4,
    )

    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(filename)

    print(f"Đã tạo {filename} với nội dung: {data}")