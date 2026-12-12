"""Register a user-provided perimeter sketch to the ICGC orthophoto."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from pyproj import Transformer


ORTHO_X = 407620.0
ORTHO_Y = 4600250.0
ORTHO_RESOLUTION = 0.2

# Vertices trace the center of the broad green line in supplied image 1.
BOUNDARY_PIXELS = [
    (449, 35), (490, 35), (527, 35), (556, 37), (585, 41), (591, 55),
    (593, 73), (586, 100), (574, 123), (562, 158), (555, 196), (551, 229),
    (547, 267), (540, 309), (537, 345), (530, 385), (538, 424), (545, 451),
    (555, 469), (556, 492), (557, 513), (533, 524), (507, 544), (488, 555),
    (462, 562), (429, 575), (397, 591), (365, 609), (342, 624), (321, 646),
    (295, 664), (272, 672), (249, 674), (232, 664), (225, 644), (217, 626),
    (196, 634), (173, 642), (161, 633), (152, 620), (151, 603), (158, 591),
    (164, 558), (165, 517), (164, 465), (162, 427), (162, 393), (172, 360),
    (185, 331), (204, 307), (234, 280), (263, 252), (297, 222), (321, 196),
    (342, 167), (366, 135), (387, 103), (407, 76), (426, 54), (449, 35),
]


def load_image(path):
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"No se puede leer {path}")
    return image


def match_affine(source, target, exclude_green=False):
    detector = cv2.SIFT_create(nfeatures=10000, contrastThreshold=0.02)
    source_gray = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY)
    target_gray = cv2.cvtColor(target, cv2.COLOR_BGR2GRAY)
    mask = None
    if exclude_green:
        hsv = cv2.cvtColor(source, cv2.COLOR_BGR2HSV)
        green = cv2.inRange(hsv, (35, 155, 80), (85, 255, 255))
        mask = cv2.bitwise_not(cv2.dilate(green, np.ones((13, 13), np.uint8)))
    feature1, descriptors1 = detector.detectAndCompute(source_gray, mask)
    feature2, descriptors2 = detector.detectAndCompute(target_gray, None)
    pairs = cv2.BFMatcher().knnMatch(descriptors1, descriptors2, k=2)
    good = [first for first, second in pairs if first.distance < 0.78 * second.distance]
    points1 = np.array([feature1[match.queryIdx].pt for match in good])
    points2 = np.array([feature2[match.trainIdx].pt for match in good])
    affine, inliers = cv2.estimateAffinePartial2D(
        points1, points2, method=cv2.RANSAC, ransacReprojThreshold=3, maxIters=10000,
    )
    count = int(np.count_nonzero(inliers))
    if affine is None or count < 8 or np.linalg.norm(affine[:, 0]) < 0.1:
        raise ValueError(f"Registro insuficiente: {len(good)} candidatos; {count} controles; {affine}")
    use = inliers.ravel().astype(bool)
    errors = np.linalg.norm(points1[use] @ affine[:, :2].T + affine[:, 2] - points2[use], axis=1)
    return affine, int(sum(use)), float(np.sqrt(np.mean(errors ** 2)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marked", type=Path)
    parser.add_argument("ortho", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--unmarked", type=Path, required=True)
    parser.add_argument("--cross-check", type=Path, nargs="*", default=[])
    parser.add_argument("--context", type=Path)
    parser.add_argument("--context-ortho", type=Path)
    args = parser.parse_args()
    marked = load_image(args.marked)
    ortho = load_image(args.ortho)
    unmarked = load_image(args.unmarked)
    first, first_count, first_error = match_affine(marked, unmarked, exclude_green=True)
    second, second_count, second_error = match_affine(unmarked, ortho)
    marked_to_unmarked = np.vstack([first, (0, 0, 1)])
    matrix = second @ marked_to_unmarked
    metadata = {
        "registration": "SIFT and RANSAC; center of supplied green line digitized manually",
        "marked_to_unmarked_inliers": first_count,
        "marked_to_unmarked_rms_px": round(first_error, 3),
        "ortho_inliers": second_count,
        "ortho_rms_m": round(second_error * ORTHO_RESOLUTION, 3),
        "meters_per_marked_image_pixel": round(float(np.linalg.norm(matrix[:, 0]) * ORTHO_RESOLUTION), 6),
    }
    if args.cross_check:
        test = np.array(BOUNDARY_PIXELS)
        checks = {}
        for check in args.cross_check:
            alternative, count, error = match_affine(unmarked, load_image(check))
            comparison = alternative @ marked_to_unmarked
            offset = test @ (matrix[:, :2] - comparison[:, :2]).T + matrix[:, 2] - comparison[:, 2]
            checks[check.name] = {
                "inliers": count,
                "rms_m": round(error * ORTHO_RESOLUTION, 3),
                "maximum_boundary_difference_m": round(float(np.max(np.linalg.norm(offset, axis=1))) * ORTHO_RESOLUTION, 3),
            }
        metadata["cross_checks"] = checks
    vertices = np.array(BOUNDARY_PIXELS) @ matrix[:, :2].T + matrix[:, 2]
    easting = ORTHO_X + (vertices[:, 0] + 0.5) * ORTHO_RESOLUTION
    northing = ORTHO_Y - (vertices[:, 1] + 0.5) * ORTHO_RESOLUTION
    xy = [[round(x, 2), round(y, 2)] for x, y in zip(easting, northing)]
    transformer = Transformer.from_crs(25831, 4326, always_xy=True)
    ll = [[round(a, 8), round(b, 8)] for a, b in zip(*transformer.transform(easting, northing))]
    # RFC 7946 exterior ring orientation.
    signed_area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(xy, xy[1:])) / 2
    if signed_area < 0:
        xy.reverse()
        ll.reverse()
    metadata.update({
        "area_m2": round(abs(signed_area)),
        "perimeter_m": round(float(np.linalg.norm(np.diff(xy, axis=0), axis=1).sum()), 1),
        "epsg25831_bounds": [round(float(min(easting)), 2), round(float(min(northing)), 2),
                            round(float(max(easting)), 2), round(float(max(northing)), 2)],
        "epsg25831_ring": xy,
        "marked_image_to_ortho_affine": matrix.tolist(),
    })
    output = {
        "type": "Feature", "properties": metadata,
        "geometry": {"type": "Polygon", "coordinates": [ll]},
    }
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    outline = ortho.copy()
    cv2.polylines(outline, [np.rint(vertices).astype(np.int32)], True, (62, 207, 48), 3, cv2.LINE_AA)
    cv2.imencode(".png", outline)[1].tofile(args.output.with_suffix(".png"))
    to_utm = np.array(((ORTHO_RESOLUTION, 0, ORTHO_X + ORTHO_RESOLUTION / 2),
                       (0, -ORTHO_RESOLUTION, ORTHO_Y - ORTHO_RESOLUTION / 2)))
    registrations = {
        "crs": "EPSG:25831", "coordinate_convention": "zero-based pixels, x right and y down",
        "image_1": {"pixel_to_utm": (to_utm @ np.vstack([matrix, (0, 0, 1)])).tolist()},
        "image_2": {"pixel_to_utm": (to_utm @ np.vstack([second, (0, 0, 1)])).tolist()},
    }
    if args.context and args.context_ortho:
        context, context_count, context_error = match_affine(load_image(args.context), load_image(args.context_ortho))
        context_to_utm = np.array(((0.5, 0, 407435.25), (0, -0.5, 4600379.75)))
        registrations["image_3"] = {
            "pixel_to_utm": (context_to_utm @ np.vstack([context, (0, 0, 1)])).tolist(),
            "inliers": context_count, "ortho_rms_m": round(context_error * 0.5, 3),
        }
    args.output.with_name("screenshot-registration.json").write_text(json.dumps(registrations, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in metadata.items() if key != "epsg25831_ring"}, indent=2))


if __name__ == "__main__":
    main()
