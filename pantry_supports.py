import math

from cadquery import Workplane
from cadquery.vis import show_object

# input variables
radius_mm: int = 14
section_length_mm: int = 178
shelf_lip_height_mm: int = 41
shelf_front_width_mm: int = 8
shelf_front_lip_tolerance_multiplier: float = 1.2
wire_size_mm: int = 4
include_top_connect: bool = True
material_around_joins_mm: int = 2
join_tolerance_mm: float = 0.2
join_height_mm: int = 7
small_peg_top_chamfer: float = 1
small_peg_side_chamfer: float = 1
show_prongs: bool = False

# calculated variables
body_length_mm: int = section_length_mm - shelf_lip_height_mm
gap_for_shelf_lip_mm: float = shelf_front_width_mm * shelf_front_lip_tolerance_multiplier


type Point = tuple[float, float]


def rotate_point(
    point: Point,
    angle_degrees: float,
    center_point: Point = (0, 0),
) -> Point:
    """
    Rotates a 2D point around a specified center point.

    point: A point representing the point to rotate.
    angle_degrees: The rotation angle in degrees (positive for ccw).
    center_point: A point representing the center of rotation.
                  Defaults to (0, 0) (the origin).

    """
    px, py = point
    cx, cy = center_point

    # Translate point so center_point becomes the origin
    translated_x = px - cx
    translated_y = py - cy

    # Convert angle from degrees to radians
    angle_radians = math.radians(angle_degrees)

    # Apply rotation formulas
    rotated_x = translated_x * math.cos(angle_radians) - translated_y * math.sin(
        angle_radians,
    )
    rotated_y = translated_x * math.sin(angle_radians) + translated_y * math.cos(
        angle_radians,
    )

    # Translate point back to original coordinate system
    final_x = rotated_x + cx
    final_y = rotated_y + cy

    return final_x, final_y


def find_arc_point(r: float, x: float) -> Point:
    if not (0 < x < r):
        msg = "Distance x must be between 0 and radius for a valid minor arc definition"
        raise ValueError(
            msg,
        )

    y_val = math.sqrt(r**2 - x**2)
    return x, y_val


def find_arc_points(radius: float, x: float) -> list[Point]:
    """Finds three points on the minor arc of a circle where the vertical chord is a
    given distance from the center.
    Assumes circle is centered at (0,0) and the chord is at x = distance, symmetric
    about the x-axis.

    :param radius: Radius of the circle (float/int).
    :param x: Distance from the center to the chord (float/int).
    :return: A list of three tuples, each containing (x, y) coordinates.
    """
    if not (0 < x < radius):
        msg = "Distance x must be between 0 and radius for a valid minor arc definition"
        raise ValueError(
            msg,
        )

    point1 = find_arc_point(radius, x)
    midpoint = (radius, 0.0)
    point2 = (x, -point1[1])

    return [point1, midpoint, point2]


def main() -> None:
    base = (
        Workplane("XY")
        .cylinder(body_length_mm, radius_mm)
        .translate((0, 0, -body_length_mm / 2))
    )
    tfl = make_top_front_lip()
    bll = make_back_left_lip()
    brl = make_back_right_lip()
    bm = make_back_middle()
    if include_top_connect:
        tflj = make_top_front_lip_positive_join()
        tflj.faces("<Z").edges().tag("seam_edge")
        tfl = tfl.union(tflj)
        tfl = tfl.edges(tag="seam_edge").fillet(1)
        bllj = make_back_left_lip_positive_join()
        bllj.faces("<Z").edges().tag("seam_edge")
        bll = bll.union(bllj)
        bll = bll.edges(tag="seam_edge").fillet(1)
        brlj = make_back_right_lip_positive_join()
        brlj.faces("<Z").edges().tag("seam_edge")
        brl = brl.union(brlj)
        brl = brl.edges(tag="seam_edge").fillet(1)

    tflj_raw = make_top_front_lip_positive_join(raw=True)
    bllj_raw = make_back_left_lip_positive_join(raw=True)
    brlj_raw = make_back_right_lip_positive_join(raw=True)
    join_negative = tflj_raw.union(bllj_raw).union(brlj_raw)
    join_negative = join_negative.translate(
        (0, 0, -(body_length_mm + shelf_lip_height_mm)),
    )
    join_negative.faces("<Z").edges().tag("seam_edge")
    neg_cyl = (
        Workplane("XY")
        .cylinder(5, radius_mm)
        .translate((0, 0, -(body_length_mm + 5 / 2)))
    )
    join_negative = join_negative.union(neg_cyl)
    join_negative = join_negative.edges(tag="seam_edge").fillet(1)
    base = base.cut(join_negative)

    tflj_raw = make_top_front_lip_positive_join()
    bllj_raw = make_back_left_lip_positive_join()
    brlj_raw = make_back_right_lip_positive_join()
    prongs = tflj_raw.union(bllj_raw).union(brlj_raw)
    prongs = prongs.translate((0, 0, -(body_length_mm + 5 / 2 + 40)))
    main_body = tfl.union(bll).union(brl).union(bm).union(base)
    if show_prongs:
        main_body = main_body.union(prongs)
    main_body.clean()
    show_object(main_body)
    main_body.export("pantry_support_short.step", tolerance=0.01, angularTolerance=0.01)


def make_top_front_lip_profile() -> Workplane:
    pts = find_arc_points(radius_mm, gap_for_shelf_lip_mm / 2)
    return (
        Workplane("XY").move(pts[0][0], pts[0][1]).threePointArc(pts[1], pts[2]).close()
    )


def make_top_front_lip() -> Workplane:
    obj = make_top_front_lip_profile()
    obj = obj.extrude(shelf_lip_height_mm)
    obj = obj.edges("|Z").fillet(1)
    return obj.faces(">Z").fillet(0.5)


def make_top_front_lip_positive_join_profile(*, raw: bool = False) -> Workplane:
    rad = radius_mm - material_around_joins_mm
    gap = gap_for_shelf_lip_mm / 2 + material_around_joins_mm
    if not raw:
        rad -= join_tolerance_mm
        gap += join_tolerance_mm
    pts = find_arc_points(rad, gap)
    return (
        Workplane("XY").move(pts[0][0], pts[0][1]).threePointArc(pts[1], pts[2]).close()
    )


def make_top_front_lip_positive_join(*, raw: bool = False) -> Workplane:
    obj = make_top_front_lip_positive_join_profile(raw=raw)
    height = join_height_mm
    if not raw:
        height -= join_tolerance_mm * 2
    obj = obj.extrude(height).translate((0, 0, shelf_lip_height_mm))
    obj = obj.edges("|Z").fillet(1)
    return obj.faces(">Z").fillet(2)


def make_back_left_lip_profile() -> Workplane:
    main_pts = find_arc_points(radius_mm, gap_for_shelf_lip_mm / 2)
    wire_pts = find_arc_points(radius_mm, wire_size_mm / 2)
    start = (-gap_for_shelf_lip_mm / 2, -wire_size_mm / 2)
    pt1 = rotate_point(main_pts[0], 180)
    pt2 = rotate_point(wire_pts[0], 90)
    pt2 = (pt2[0], pt2[1] - wire_size_mm)
    return Workplane("XY").move(*start).lineTo(*pt1).radiusArc(pt2, radius_mm).close()


def make_back_left_lip() -> Workplane:
    obj = make_back_left_lip_profile()
    obj = obj.extrude(shelf_lip_height_mm)
    obj = obj.edges("|Z").fillet(1)
    return obj.faces(">Z").fillet(0.5)


def make_back_left_lip_positive_join_profile(*, raw: bool = False) -> Workplane:
    rad = radius_mm - material_around_joins_mm
    gap = gap_for_shelf_lip_mm / 2 + material_around_joins_mm
    wire = wire_size_mm / 2 + material_around_joins_mm
    if not raw:
        rad -= join_tolerance_mm
        gap += join_tolerance_mm
        wire += join_tolerance_mm
    start = (-gap, -wire)
    main_pts = find_arc_points(rad, gap)
    wire_pts = find_arc_points(rad, wire)
    pt1 = rotate_point(main_pts[0], 180)
    pt2 = rotate_point(wire_pts[0], 90)
    pt2 = (pt2[0], pt2[1] - wire * 2)
    return Workplane("XY").move(*start).lineTo(*pt1).radiusArc(pt2, rad).close()


def make_back_left_lip_positive_join(*, raw: bool = False) -> Workplane:
    obj = make_back_left_lip_positive_join_profile(raw=raw)
    height = join_height_mm
    if not raw:
        height -= join_tolerance_mm * 2
    obj = obj.extrude(height).translate((0, 0, shelf_lip_height_mm))
    obj = obj.edges("|Z").fillet(small_peg_side_chamfer)
    return obj.faces(">Z").fillet(small_peg_top_chamfer)


def make_back_right_lip() -> Workplane:
    obj = make_back_left_lip_profile()
    obj = obj.extrude(shelf_lip_height_mm).mirror("XZ")
    obj = obj.edges("|Z").fillet(1)
    return obj.faces(">Z").fillet(0.5)


def make_back_right_lip_positive_join(*, raw: bool = False) -> Workplane:
    obj = make_back_left_lip_positive_join_profile(raw=raw)
    height = join_height_mm
    if not raw:
        height -= join_tolerance_mm * 2
    obj = obj.extrude(height).translate((0, 0, shelf_lip_height_mm)).mirror("XZ")
    obj = obj.edges("|Z").fillet(small_peg_side_chamfer)
    return obj.faces(">Z").fillet(small_peg_top_chamfer)


def make_back_middle() -> Workplane:
    obj = make_top_front_lip_profile()
    obj = obj.extrude(shelf_lip_height_mm - wire_size_mm)
    obj = obj.edges("|Z").fillet(1)
    obj = obj.faces(">Z").fillet(0.5)
    return obj.mirror("ZY")


main()
