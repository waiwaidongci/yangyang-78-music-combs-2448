TITLE = "杉弦乐盒·替换音梳夹具组批"
SUMMARY = "按固定孔型归并纸带乐盒音梳几何测值，找出可作为夹具实物基准的档案样件。"
ALG = "分孔型标准化 PAM k-medoids"
FIELDS = {
    "mount_family": "text",
    "stock_code": "text",
    "tooth_pitch_mm": "nonnegative",
    "base_thickness_mm": "nonnegative",
    "mount_distance_mm": "nonnegative",
    "tuning_deviation_cents": "number",
}
SETTINGS = {
    "medoids_per_family": (2, 1, 5),
    "pitch_tolerance_mm": (0.15, 0.01, 1.0),
    "base_tolerance_mm": (0.20, 0.01, 1.0),
    "mount_tolerance_mm": (0.30, 0.01, 2.0),
    "tuning_tolerance_cents": (8.0, 0.5, 30.0),
}
REQUIRED_GROUPS = ("reference", "candidate")
ACTIONS = ("fixture_match", "custom_setup", "unsupported_mount")
FEATURE_RANGES = {
    "tooth_pitch_mm": (0.5, 8.0),
    "base_thickness_mm": (0.3, 8.0),
    "mount_distance_mm": (5.0, 150.0),
    "tuning_deviation_cents": (-150.0, 150.0),
}
# 量证按 0.001 mm 出数。登记值先归一到证书刻度，再做标准化与距离比较，
# 这样毫米表与英寸表换算回来的同一个读数会得到同一组几何，不会因浮点尾差改换留样。
LENGTH_FIELDS = ("tooth_pitch_mm", "base_thickness_mm", "mount_distance_mm")
MEASUREMENT_DECIMALS = 3
TOLERANCE_SETTINGS = (
    "pitch_tolerance_mm", "base_tolerance_mm", "mount_tolerance_mm", "tuning_tolerance_cents",
)
