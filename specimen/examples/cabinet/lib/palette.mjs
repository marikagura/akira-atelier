// 墨与彩：每个颜色都是 [昼, 夜] 一对。昼是暖棕墨刻在奶白纸上，夜是浅金的线
// 刻在檀黑的纸上，彩更深、光更亮。颜色写 #RRGGBB 或带透明度的 #RRGGBBAA。

/** a: 0–1 的透明度 → 两位十六进制 */
export function alpha(hex, a) {
  const v = Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, "0");
  return hex.slice(0, 7) + v;
}

export const pair = (day, night) => [day, night ?? day];

export const INK = {
  /** 主刻线 */
  line: pair("#2B2119", "#E8DCC0"),
  /** 次一档的线（排线里浅的那组、远处的边） */
  line2: pair("#4A3D30", "#CBBE9F"),
  /** 更浅的辅助线（纸上的阴影排线） */
  line3: pair("#7A6B5C", "#988C72"),
  /** 玻璃的边 */
  glass: pair("#6B5F55", "#C2B79E"),
  /** 高光（玻璃的反光、湿面的亮点） */
  shine: pair("#FFFFFF", "#FFF4DA"),
  /** 图版的纸（盖住后面的线用） */
  paper: pair("#FFFDF9", "#18130E"),
  /** 架子那一面墙的纸 */
  wall: pair("#F6EDE4", "#16110C"),
  /** 投影的颜色（淡彩那一层） */
  shadow: pair("#5A4636", "#000000"),
  /** 蛾眉红 */
  wine: pair("#A34B62", "#D28AA1"),
  rose: pair("#C48099", "#DDA5BA"),
};

/** 淡彩：昼按正片叠底（像水彩铺在纸上），夜按正常叠（彩本身调暗、调浓） */
export function wash(day, night, aDay = 0.55, aNight = 0.7) {
  return { c: [alpha(day, aDay), alpha(night, aNight)], m: ["multiply", "normal"] };
}

/** 光：昼是一点暖白的柔光，夜是滤色（亮处更亮） */
export function glow(day, night, aDay = 0.5, aNight = 0.55) {
  return { c: [alpha(day, aDay), alpha(night, aNight)], m: ["screen", "screen"] };
}
