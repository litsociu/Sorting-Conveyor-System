import cv2
from collections import deque, Counter

# Mở camera. Nếu dùng webcam laptop thường là 0.
# Nếu có nhiều camera, thử đổi thành 1, 2...
cap = cv2.VideoCapture(0)

detector = cv2.QRCodeDetector()

# Lưu vài kết quả gần nhất để chống đọc nhiễu
recent_reads = deque(maxlen=5)

def decide_action(qr_text):
    """
    Chuyển nội dung QR thành lệnh phân loại.
    """
    if qr_text == "BOX_01_STRAIGHT":
        return "STRAIGHT"

    if qr_text == "BOX_02_SIDE":
        return "SIDE"

    return "UNKNOWN"

while True:
    ret, frame = cap.read()

    if not ret:
        print("Không đọc được camera.")
        break

    data, points, _ = detector.detectAndDecode(frame)

    if points is not None:
        points = points.astype(int)

        # Vẽ khung quanh QR
        for i in range(len(points[0])):
            p1 = tuple(points[0][i])
            p2 = tuple(points[0][(i + 1) % len(points[0])])
            cv2.line(frame, p1, p2, (0, 255, 0), 2)

    if data:
        recent_reads.append(data)

        # Chỉ chấp nhận khi cùng một QR được đọc ổn định ít nhất 3 lần
        most_common, count = Counter(recent_reads).most_common(1)[0]

        if count >= 3:
            action = decide_action(most_common)

            cv2.putText(
                frame,
                f"QR: {most_common} | ACTION: {action}",
                (30, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2,
            )

            print(f"QR đọc được: {most_common} -> Lệnh: {action}")

            # Sau khi nhận ổn định, xóa bộ nhớ tạm để tránh gửi lặp liên tục
            recent_reads.clear()

    cv2.imshow("QR Sorting Camera", frame)

    # Nhấn q để thoát
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()