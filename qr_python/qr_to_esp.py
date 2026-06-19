import cv2
import serial
import time
from serial.tools import list_ports
from collections import deque, Counter


BAUD_RATE = 9600
CAMERA_INDEX = 0

# Chu trình SIDE của ESP32 khoảng:

SEND_COOLDOWN = 15.0


def find_esp32_port():
    ports = list(list_ports.comports())

    if not ports:
        raise RuntimeError("Không tìm thấy cổng Serial nào. Kiểm tra lại ESP32 và cáp USB.")

    print("Các cổng Serial đang có:")
    for p in ports:
        print(f"- {p.device} | {p.description} | {p.manufacturer}")

    candidates = []

    for p in ports:
        device = p.device
        description = p.description or ""
        manufacturer = p.manufacturer or ""
        hwid = p.hwid or ""

        info = f"{device} {description} {manufacturer} {hwid}".lower()

        # macOS nên dùng /dev/cu.*
        if not device.startswith("/dev/cu."):
            continue

        if "bluetooth" in info:
            continue

        score = 0

        if "usbserial" in device.lower():
            score += 100

        if "usbmodem" in device.lower():
            score += 100

        keywords = [
            "esp32",
            "arduino",
            "usb serial",
            "usb-serial",
            "ch340",
            "ch341",
            "wch",
            "cp210",
            "cp210x",
            "silicon labs",
            "usbserial",
            "usbmodem",
        ]

        for kw in keywords:
            if kw in info:
                score += 10

        if score > 0:
            candidates.append((score, p))

    if not candidates:
        raise RuntimeError("Có cổng Serial nhưng không nhận ra ESP32. Kiểm tra driver CH340/CP210x.")

    candidates.sort(key=lambda x: x[0], reverse=True)

    print("\nCổng được ưu tiên:")
    for score, p in candidates:
        print(f"- {p.device} | score={score} | {p.description}")

    for score, p in candidates:
        try:
            print(f"\nĐang kết nối ESP32 tại: {p.device}")
            ser = serial.Serial(p.device, BAUD_RATE, timeout=1)
            time.sleep(2)
            ser.reset_input_buffer()
            print(f"Đã kết nối ESP32: {p.device}")
            return ser
        except Exception as e:
            print(f"Không mở được {p.device}: {e}")

    raise RuntimeError("Không thể mở cổng ESP32.")


def decide_action(qr_text):
    """
    Nhận nội dung QR và chuyển thành STRAIGHT hoặc SIDE.
    Code này xử lý được cả chữ hoa và chữ thường:
    box_01_straight
    BOX_01_STRAIGHT
    box_02_side
    BOX_02_SIDE
    """
    text = qr_text.strip().upper()

    if text == "BOX_01_STRAIGHT":
        return "STRAIGHT"

    if text == "BOX_02_SIDE":
        return "SIDE"

    return "UNKNOWN"


def main():
    esp32 = find_esp32_port()

    cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_AVFOUNDATION)

    if not cap.isOpened():
        print(f"Không mở được camera index {CAMERA_INDEX}.")
        print("Nếu dùng camera ngoài, thử đổi CAMERA_INDEX = 1 hoặc 2.")
        esp32.close()
        return

    detector = cv2.QRCodeDetector()
    recent_reads = deque(maxlen=5)

    last_sent_action = None
    last_sent_time = 0

    print("\nHỆ THỐNG QR SORTING ĐÃ SẴN SÀNG")
    print("Đưa QR vào camera.")
    print("Nhấn q trong cửa sổ camera hoặc Ctrl+C trong Terminal để dừng.\n")

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("Không đọc được frame từ camera.")
                break

            data, points, _ = detector.detectAndDecode(frame)

            if points is not None:
                points = points.astype(int)

                for i in range(len(points[0])):
                    p1 = tuple(points[0][i])
                    p2 = tuple(points[0][(i + 1) % len(points[0])])
                    cv2.line(frame, p1, p2, (0, 255, 0), 2)

            if data:
                recent_reads.append(data)

                most_common, count = Counter(recent_reads).most_common(1)[0]

                # Chỉ chấp nhận khi đọc cùng QR ổn định ít nhất 3 lần
                if count >= 3:
                    action = decide_action(most_common)
                    now = time.time()

                    if action != "UNKNOWN":
                        # Chống gửi lặp liên tục cùng một QR
                        if action != last_sent_action or now - last_sent_time > SEND_COOLDOWN:
                            message = f"CMD:{action}\n"
                            esp32.write(message.encode("utf-8"))

                            print(f"QR: {most_common} -> ESP32: {message.strip()}")

                            last_sent_action = action
                            last_sent_time = now
                        else:
                            print(f"Đã bỏ qua lệnh lặp quá nhanh: {action}")

                    else:
                        print(f"QR không hợp lệ: {most_common}")

                    recent_reads.clear()

                    cv2.putText(
                        frame,
                        f"QR: {most_common} -> {action}",
                        (30, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 0),
                        2,
                    )

            cv2.putText(
                frame,
                "Press q to quit",
                (30, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2,
            )

            cv2.imshow("QR Sorting Camera", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except KeyboardInterrupt:
        print("\nĐã dừng bằng Ctrl+C.")

    finally:
        cap.release()
        esp32.close()
        cv2.destroyAllWindows()
        print("Đã đóng camera và Serial.")


if __name__ == "__main__":
    main()