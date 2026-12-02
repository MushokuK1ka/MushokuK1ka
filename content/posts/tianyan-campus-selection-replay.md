---
title: "在充电站的三维模型、接线图和回放曲线之间定位同一台设备"
date: "2026-11-29"
description: "从空白 3D 工程做两台可点选的充电桩，读取三小时 CSV，让模型高亮、接线面板和曲线共享设备选择，并区分零值与缺测。"
---

从一台桩的塑料外壳上点一下鼠标，接线面板该亮哪条支路？旁边的曲线又该读哪一行？可以先用两个方块把这件事做通，再换精细模型。这个练习从空白 Unity 或团结 3D 工程开始，使用两台虚构设备、三小时数据和一张只有两条支路的接线面板。所有读数都在本地，改一格 CSV 就能重做实验。

运行后，两台小桩并排显示。选中的桩呈黄色，另一台呈灰色。可以点外壳，也可以按面板上的支路按钮切换设备。把时间停在 09:00：A 应显示 `0 kW`，B 应显示 `—`。看这两格就能分辨程序有没有把缺测当成零。

## 从一块桩面找到整台设备

1. 用 **3D（Built-in）** 模板创建工程，保留默认的方向光。把 Main Camera 的 Position 设为 `(0, 1, -7)`，Rotation 设为 `(0, 0, 0)`。相机将沿世界 Z 轴正向看向场景。
2. 在 Hierarchy 里 **Create Empty**，命名为 `DemoA`，Position 设为 `(-1.2, 0, 0)`。右键 `DemoA → 3D Object → Cube`，将子物体命名为 `Shell`，局部 Position 设为 `(0, 1, 0)`，Scale 设为 `(0.7, 2, 0.5)`。保留方块自带的 Box Collider，这是鼠标射线可以命中的形状。
3. 复制整个 `DemoA`，将副本改名为 `DemoB`，根的 Position 改为 `(1.2, 0, 0)`。两个外壳都可以叫 `Shell`。它们的父节点已经区分了左右两台桩。在 Game 页选择约 **960 × 540** 的画面，左上角留给数据面板。

<figure class="workflow-map">
<a href="/images/project-guides/tianyan-campus-selection-replay.svg" aria-label="打开设备点选与回放原图"><img src="/images/project-guides/tianyan-campus-selection-replay.svg" width="600" height="920" loading="lazy" decoding="async" alt="点中 B 的碰撞体后，设备标识 B 同时决定高亮哪条支路和读取哪行样本。下方并排绘出 A 在 09 时为零、B 在同一时刻缺测的两条曲线。"></a>
<figcaption>选桩决定读哪一行，回放时间决定看哪一列。在 09:00 切换两台桩，可以看到零值落在横轴上，缺测处留白。点击图可放大。</figcaption>
</figure>

柜门、屏幕、插座可能各有一个碰撞体。如果硬编码“点中名字叫 Shell 的网格就选 A”，点第二个 Shell 时就会出错。下面的代码检查命中物体在 A 或 B 的哪一棵子树里。正式园区的设备更多，载入时会建立碰撞体到设备标识的索引。接线图还记录每条线的两个端点。选设备可以找到接在哪些线上，选线也能反查两端的设备。

## 用同一时刻读三种画面

在 `Assets` 目录里新建 UTF-8 纯文本文件 `readings.csv`，填入下面三行。注意 B 的两个逗号是相邻的，只给缺失的 09:00 留一个空字段。如果系统隐藏扩展名，保存后确认文件没有变成 `readings.csv.txt`。

```csv
id,08,09,10
A,6,0,3
B,2,,4
```

练习把列固定为 08、09、10 三个小时。字典键 A、B 是设备标识；后面的每个字段都是该小时的平均功率，单位 kW。A 在 09:00 既有样本，值又确实为零。B 在同一小时缺一条记录，前后两点之间应当断开，不能插入一个假零，也不能拉一根直线假定中间发生了什么。

在 `Assets` 创建 `CampusMini.cs`，用下方整段代码替换文件。第一部分负责读表和选设备，`DrawTrend` 按同一个设备标识画曲线，`OnGUI` 只负责面板。无需导入图表库或创建 Canvas。鼠标代码使用内置 Input Manager；如果工程只启用了新输入系统，在 **Edit → Project Settings → Player → Other Settings → Active Input Handling** 选择 **Both**，按编辑器提示重启。

```csharp
using System.Globalization;
using System.Collections.Generic;
using UnityEngine;

public class CampusMini : MonoBehaviour
{
    public Transform a, b;
    public TextAsset readings;
    public Camera view;
    readonly Dictionary<string, float?[]> series = new Dictionary<string, float?[]>();
    string selected = "A";
    int hour;
    readonly Rect panel = new Rect(10, 10, 260, 208);

    void Awake()
    {
        string[] lines = readings.text.Trim().Split('\n');
        for (int i = 1; i < lines.Length; i++)
        {
            string[] cell = lines[i].Trim().Split(',');
            if (cell.Length != 4) throw new System.FormatException(lines[i]);
            // 数组各格初始为 null，遇到空字段就保留缺测。
            var row = new float?[3];
            for (int h = 0; h < row.Length; h++)
                if (cell[h + 1].Length > 0)
                    row[h] = float.Parse(cell[h + 1], CultureInfo.InvariantCulture);
            series.Add(cell[0], row);
        }
        Select("A");
    }

    public void Select(string id)
    {
        selected = id;
        foreach (Transform root in new[] {a, b})
        {
            var tint = new MaterialPropertyBlock();
            Color color = root == (id == "A" ? a : b) ? Color.yellow : Color.gray;
            tint.SetColor("_Color", color);
            tint.SetColor("_BaseColor", color);
            foreach (Renderer r in root.GetComponentsInChildren<Renderer>())
                r.SetPropertyBlock(tint);
        }
    }

    void Update()
    {
        if (!Input.GetMouseButtonDown(0)) return;
        Vector3 mouse = Input.mousePosition;
        // 面板原点在左上，鼠标原点在左下。先换算位置，避免点到面板后面的桩。
        if (panel.Contains(new Vector2(mouse.x, Screen.height - mouse.y))) return;
        if (!Physics.Raycast(view.ScreenPointToRay(mouse), out RaycastHit hit)) return;
        if (hit.transform.IsChildOf(a)) Select("A");
        if (hit.transform.IsChildOf(b)) Select("B");
    }

    public string ReadAt(int h)
    {
        float? value = series[selected][h];
        return value.HasValue ? value.Value.ToString("0.##", CultureInfo.InvariantCulture) + " kW" : "—";
    }

    void DrawTrend(Rect area)
    {
        if (Event.current.type != EventType.Repaint) return;
        Vector2? previous = null;
        Color original = GUI.color;
        GUI.color = Color.cyan;
        for (int h = 0; h < 3; h++)
        {
            float? sample = series[selected][h];
            // 缺一小时就断开折线，否则前后两个读数之间会多出一段直线。
            if (!sample.HasValue) { previous = null; continue; }
            float x = Mathf.Lerp(area.xMin + 8, area.xMax - 8, h / 2f);
            float y = Mathf.Lerp(area.yMax - 5, area.yMin + 5, sample.Value / 6f);
            Vector2 point = new Vector2(x, y);
            GUI.DrawTexture(new Rect(x - 2, y - 2, 4, 4), Texture2D.whiteTexture);
            if (previous.HasValue)
            {
                Vector2 start = previous.Value, delta = point - start;
                Matrix4x4 before = GUI.matrix;
                GUIUtility.RotateAroundPivot(Mathf.Atan2(delta.y, delta.x) * Mathf.Rad2Deg, start);
                GUI.DrawTexture(new Rect(start.x, start.y - 1, delta.magnitude, 2), Texture2D.whiteTexture);
                GUI.matrix = before;
            }
            previous = point;
        }
        GUI.color = original;
    }

    void OnGUI()
    {
        GUILayout.BeginArea(panel, GUI.skin.box);
        GUILayout.Label("Feeder");
        GUILayout.BeginHorizontal();
        if (GUILayout.Button("Branch A")) Select("A");
        if (GUILayout.Button("Branch B")) Select("B");
        GUILayout.EndHorizontal();
        GUILayout.Label("Feeder / " + selected + "    " + (8 + hour) + ":00    " + ReadAt(hour));
        hour = Mathf.RoundToInt(GUILayout.HorizontalSlider(hour, 0, 2));
        GUILayout.BeginHorizontal();
        for (int h = 0; h < 3; h++)
            if (GUILayout.Button((8 + h) + ":00\n" + ReadAt(h))) hour = h;
        GUILayout.EndHorizontal();
        DrawTrend(GUILayoutUtility.GetRect(180, 48));
        GUILayout.EndArea();
    }
}
```

把脚本拖到 Hierarchy 中的 Main Camera 上。在 Inspector 把 **DemoA 根**拖到 **A** 槽、**DemoB 根**拖到 **B** 槽，把 `readings.csv` 拖到 **Readings**，把 **Main Camera** 拖到 **View**。保存场景，按 **Play**。点左上角 **Branch B**，再点场景里的 A，两种入口都应当改变黄色外壳、支路名和下方三列读数。

如果出现两台桩一起变色，或读表时程序报错，分别检查材质和列号。

- 给每个渲染器设置颜色时，脚本传入的是 `MaterialPropertyBlock`。两个外壳可以共享材质，同一时刻仍各有各的颜色。直接给共享材质改色，会让两台桩一起变黄。[Unity 的 MaterialPropertyBlock](https://docs.unity3d.com/2022.3/Documentation/ScriptReference/MaterialPropertyBlock.html)
- CSV 第 0 列放设备标识，08:00 的功率在第 1 列，因此读的是 `cell[h + 1]`。如果开始播放就报 `FormatException`，先看被当成功率读取的是否其实是字母 `A`。若表头顺序或小时数改变，也要相应修改练习的固定列约定。

## 接线关系与空间位置分开核对

先按下面三次操作观察。A 与 B 在同一时刻的不同结果，可以把读表、点选和画线三个环节分开检查。

| 操作 | 场景与支路 | 数据与曲线 |
| --- | --- | --- |
| 初次进入，选中 A，按 09:00 | A 的外壳黄色，面板显示 Feeder / A | 读数 0 kW，09:00 有一个位于底部的实点 |
| 保持 09:00，点 B 的外壳 | B 变黄，支路切到 Feeder / B | 读数为破折号，08:00 和 10:00 两点之间留白 |
| 保持 B，按 10:00 | 设备和支路仍是 B | 读数为 4 kW |

退出 Play，把 CSV 中的 `B,2,,4` 改成 `B,2,0,4`，等编辑器重新导入，再运行同样的三步。现在 B 在 09:00 应显示 `0 kW`，曲线应经过底部实点。这次只改了一个字段，如果 A 的颜色或接线关系也变了，就该检查是不是把时间状态写进了选择逻辑。练习图的纵轴按示例固定为 **0 至 6 kW**，替换其他量程的数据时需相应调整。

实际园区把车辆会话与各桩的逐时功率分开保存。整次充电的累计电量（kWh）可能跨越好几个小时，不能直接填到某一个小时的平均功率（kW）里。有的桩有功率读数，却没有可显示的车辆会话。界面仍可画功率曲线，是否放置车辆要看另一份记录。

模型与接线图都能选中同一台设备，也不能据此判断车位就画对了。项目把车棚侧视图与参考场景对照，发现预览版车位相对棚檐偏向车道一侧。等这套两桩练习换上自己的模型时，可以先逐条点选支路，再换到俯视和侧视，单独核对车位线、车辆与棚檐的位置。
