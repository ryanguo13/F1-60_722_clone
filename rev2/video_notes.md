# F1-60 722 EC 原型的影像测量

资料取自 GEONWORKS 的 [F1-60 722 EC 直播回放](https://www.youtube.com/watch?v=9K9gfXPvzw8)，画面中的 Fusion 工程名为 `F1-6XEC_722 v3`。回放展示的是 HHKB 静电容样机。本次设计采用 MX WKL，借用原型的外形和结构思路。开关、挡块、内胆、支承、螺孔与接口应依本版 CAD 和所选实物复核。

## 可以直接读到的数值

| 画面 | 读数及基准 |
| --- | --- |
| [22:12](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=1332s) | AutoCAD 中叠放 Frog Mini 和 DynaCap 相关轮廓，横纵两处各差 0.0500 mm。此数值只适用于当时对比的局部轮廓。 |
| [1:02:24](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3744s) 及 [1:04:39](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3879s) | 前缘理论尖角到金属壳底面 **17 mm**，底面至前排轴芯参考点 **22.29 mm**。脚垫露出部分另计。后者随开关改变。 |
| [1:04:24](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3864s) | EC 剖面标有 1.5、4.45、1.51、3.24 mm。图中定位板上下各有一道圆截面弹性条。EC 的板间距没有套用到 MX。 |

## 从投影估算的尺寸

下表的数值用于重建比例，并非原厂加工尺寸。单位为 mm。左右方向均以使用者面向键盘为准。像素数来自不同大小的播放器画面，只在同一帧内相除。

| 部位 | 估算值 | 依据 |
| --- | --- | --- |
| 壳宽 | 约 295 至 296 | [1:27:22](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=5242s) 正视图中壳宽约 1012 px，第一行两端键心距约 913 px，按 14 × 19.05 mm 校准。两侧可见窄边约 3 至 3.5。 |
| 顶面深及倾角 | 约 120，约 9° | [1:04:39](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3879s) 同幅侧视图和 A–A 剖面中，17 mm 对应约 145 px。外顶面水平投影约 1007 px，高差约 159 px。用斜边长度折算深度，用高差与水平投影之比反推倾角。 |
| 后高与壁面 | 约 35.8，前后壁垂直于顶面 | 由 17 + 120 × sin(9°) 得到。理论底面沿桌面方向深度约 121.5。外棱可见小圆角，约 R1.5。 |
| 后横条 | 高约 8，向壳内和壳外各约 2，中心距壳底约 10 | [1:02:44](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3764s) 后壁放大剖面与 [1:04:39](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3879s) 总剖面互证。外露面上下有圆角。 |
| USB-C 口 | 中心距右端约 30，距底约 22，估算误差约 1 至 2 | [58:55](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3535s) 后视斜投影中相邻键心水平差约 185 px，端口至端面约 294 px。[59:03](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3543s) 小板取出后可见台阶。端口位于深灰横条上方，横条近端距侧边约 5。 |
| 脚垫 | 前后深约 8.4，露出约 1，中心距后底边约 10、前底边约 9 | [1:04:39](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3879s) 两脚垫在侧投影各约 71 px，露出约 8 px。该视图不能确定横向位置。 |
| 夹持与锁点 | 前后三对锁点，前后胶条约 Ø3 | [57:56](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3476s) 和 [58:30](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3510s) 可见两端和中间的孔位，后胶条在 USB 区域中断。没有读到螺纹规格。 |
| 内置配重 | 三块铜色圆角件，单块约 80 × 60，中心距约 94，阶梯厚约 8 和 4 | [1:19:51](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=4791s) 斜投影中壳宽方向横向跨度约 681 px，相邻配重跨度约 218 px，各块有两个前后分布的孔。左块有多个浅避让槽。两个厚度由 A–A 剖面估算。该帧正在另画掌托。 |

[1:14:53 的渲染](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=4493s) 展示银白外壳和青绿色白字键帽。[1:27:22 的俯视图](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=5242s) 使用深色键帽。画面无法确定真实表面处理、配重材质、底面铭牌尺寸、螺纹深度以及各处公差。上述比例不应直接作为原装零件互换或开料依据。

## 与后续视频交叉核对

- [EC Compatible 2，28:38](https://www.youtube.com/watch?v=t3DUs5S8Jt0&t=1718s) 的正投影视图可见窄侧边和前后宽边。
- [HHKB Final Prototype，45:58](https://www.youtube.com/watch?v=NqCcKtChTF0&t=2758s) 可见六个矩形圆角脚槽及槽内螺钉孔。[49:31](https://www.youtube.com/watch?v=NqCcKtChTF0&t=2971s) 的底壳内侧有三块独立配重，右后小板中心距右侧约 34 mm。
- [MX HHKB 6U 组装，32:50](https://www.youtube.com/watch?v=4IiaOWA9xV4&t=1970s) 同样能看到三块配重及左侧浅槽。[40:02](https://www.youtube.com/watch?v=4IiaOWA9xV4&t=2402s) 再次看到六个脚槽。这些后续版本和最早 EC 原型可能不同。
