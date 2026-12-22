import cv2


POINT_COUNT = 9


# 鼠标回调函数
def mouse_callback(event, x, y, flags, param):
    if event != cv2.EVENT_LBUTTONDOWN or len(points) >= POINT_COUNT:
        return

    b, g, r = img[y, x]
    points.append(((x, y), (r, g, b)))
    print(f"点 {len(points)}: 坐标 ({x}, {y}), RGB值 ({r}, {g}, {b})")
    cv2.circle(img, (x, y), 5, (0, 0, 255), -1)


def save_points_to_file(filename, points):
    with open(filename, "w") as file:
        for i, (coords, _) in enumerate(points, 1):
            file.write(f"block_r{i} = exchange({coords})\n")


def main():
    global img, points

    img = cv2.imread("44.jpg")
    if img is None:
        raise SystemExit("无法读取 44.jpg，请检查当前目录中的图像文件。")
    points = []

    cv2.namedWindow("Image")
    try:
        cv2.setMouseCallback("Image", mouse_callback)
        while len(points) < POINT_COUNT:
            cv2.imshow("Image", img)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        # Save outside the callback; the next iteration cannot reopen the window.
        if len(points) == POINT_COUNT:
            save_points_to_file("points.txt", points)
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
