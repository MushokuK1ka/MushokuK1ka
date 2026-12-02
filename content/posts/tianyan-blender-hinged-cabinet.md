---
title: "用 Blender 做一扇能在 Unity 里打开的柜门"
date: "2026-11-28"
description: "从空场景做一个铰链柜门，导出带层级的 FBX，在 Unity 中绑定门轴，比较开门前后的端点位置。"
---

目标是做出一件能操作的物体：按一下按钮，柜门打开 90°，把手跟着移动，柜里的搁板留在原位。天演测控柜样件有观察窗、门灯和五块插卡。第一次练习只需要柜壳、搁板、门板和把手。零件少了，轴放错几厘米也容易看出来。

准备 Blender 和带 3D 模板的 Unity 或团结编辑器。下面用 Blender 的 Python 脚本生成模型，脚本在 Blender 自带的编辑器运行，无需另装 Python。教程尺寸以米计，用的是虚构的小柜子。

## 先决定哪些零件一起动

从上方观察，在门板贴近铰链的一端做个记号。开门时，把手应当画出一段圆弧，记号则应留在铰链的位置。拖动下图的角度，比较两幅图中方块与空心圆的距离。

<figure class="project-diagram door-pivot-demo">
<figcaption>从上方看，门沿哪条弧线打开？</figcaption>
<div class="pivot-pair">
<div class="pivot-panel"><strong>绕铰链转</strong><div class="pivot-stage" aria-hidden="true"><span class="pivot-shell"></span><span class="pivot-leaf"></span><span class="pivot-pin"></span></div></div>
<div class="pivot-panel pivot-panel-middle"><strong>绕门心转</strong><div class="pivot-stage" aria-hidden="true"><span class="pivot-shell"></span><span class="pivot-leaf"></span><span class="pivot-pin"></span></div></div>
</div>
<p class="pivot-legend">空心圆是固定铰链，小方块是门板原本贴着铰链的一端。斜纹区域表示柜内空间。</p>
<p class="pivot-reading">开门 45° 时，左图的小方块仍在铰链里；右图的小方块已经离开铰链，转进柜内。</p>
</figure>

<figure class="workflow-map">
<a href="/images/project-guides/tianyan-blender-hinged-cabinet.svg" aria-label="打开柜门制作与导入原图"><img src="/images/project-guides/tianyan-blender-hinged-cabinet.svg" width="600" height="776" loading="lazy" decoding="async" alt="Blender 的柜体按运动关系分为两支，经 FBX 导入 Unity。下方俯视图画出门尖绕固定铰链转过 90° 的轨迹。"></a>
<figcaption>沿着层级看两个端点：ClosedTip 随门转动，OpenTip 留在柜体上，给门尖标出开到位的位置。点击图可放大。</figcaption>
</figure>

先在电脑上建一个空目录，例如 `cabinet-lesson`。在 Blender 选择 **File → New → General**，在 3D 视图按 `A` 选中默认物体，按 `X` 确认删除。把新文件保存为该目录下的 `cabinet.blend`。切到 **Scripting** 工作区，在文本编辑器点 **New**，粘贴以下代码，点 **Run Script**。代码会在同一目录写出 `WorkshopCabinet.fbx`。第一次运行请用空目录，以免覆盖同名练习文件。

```python
import bpy
from pathlib import Path

if not bpy.data.filepath:
    raise RuntimeError("请先把新的 Blender 文件保存到练习目录")
if "WorkshopCabinet" in bpy.data.objects:
    raise RuntimeError("这个文件里已经有练习模型")

def empty(name, parent, xyz):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = xyz
    obj.empty_display_size = 0.06
    return obj

def box(name, parent, xyz, size):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.location = xyz
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj

root = empty("WorkshopCabinet", None, (0, 0, 0))
box("Back", root, (0, 0.18, 0.6), (0.8, 0.04, 1.2))
for x in (-0.39, 0.39):
    box("Side", root, (x, 0, 0.6), (0.02, 0.36, 1.2))
box("Shelf", root, (0, 0, 0.5), (0.76, 0.34, 0.03))

hinge = empty("Hinge", root, (-0.40, -0.21, 0.6))
box("Door", hinge, (0.40, 0, 0), (0.80, 0.025, 1.16))
box("Handle", hinge, (0.70, -0.025, 0), (0.04, 0.05, 0.14))
empty("ClosedTip", hinge, (0.8, 0, 0))
# 目标点挂在柜体上，开门时才会留在原处。
empty("OpenTip", root, (-0.40, -1.01, 0.6))

bpy.ops.object.select_all(action='DESELECT')
for obj in [root, *root.children_recursive]:
    obj.select_set(True)
bpy.context.view_layer.objects.active = root
fbx = Path(bpy.data.filepath).with_name("WorkshopCabinet.fbx")
bpy.ops.export_scene.fbx(filepath=str(fbx), use_selection=True,
    object_types={'MESH', 'EMPTY'}, axis_forward='-Z', axis_up='Y',
    apply_scale_options='FBX_SCALE_UNITS', bake_anim=False)
```

回到 **Layout**，按 `Home`（或 **View → Frame All**）查看全部物体。大纲视图中展开 `WorkshopCabinet`：`Door`、`Handle`、`ClosedTip` 都在 `Hinge` 下，`Shelf` 和 `OpenTip` 在柜体根节点下。按 `Ctrl+S` 保存带模型的 Blender 文件。

这里最容易写错的是门板的横坐标。铰链已在柜体左边，门板中心再向右 **0.40 m**，刚好是门宽的一半。代码里的 `(0.40, 0, 0)` 是相对父节点的坐标。如果把中心也设为零，门会有一半伸到铰链左侧。可以在物体模式选中 `Hinge`，按 `R`、`Z`、输入 `-90` 并回车。从上方看，门尖应落在 `OpenTip` 上。按 `Ctrl+Z` 回到关门姿态。

## 把层级一起交给引擎

脚本已经导出了 FBX。以后自己更换了网格，可以从 **File → Export → FBX** 再导出。先在大纲视图选中柜体根和全部子物体，勾选 **Selected Objects**，对象类型同时保留 **Mesh** 与 **Empty**，轴设为 **-Z Forward、Y Up**，单位缩放选 **FBX Units Scale**，关闭动画烘焙。门轴和两个端点都是空对象，只导出网格会丢掉三个参考点。

1. 在 Unity Hub 或团结 Hub 创建一个 **3D** 工程，把 FBX 拖进 Project 面板的 `Assets`。在 Project 面板选中 FBX，打开 Inspector 的 **Model** 页，保持导入比例为 1 并采用文件单位。再把 FBX 从 Project 拖入 **Hierarchy**。
2. 展开场景中的模型实例，找出 `Hinge`、`ClosedTip` 和 `OpenTip`。门宽应在场景里占 **0.8 个 Unity 单位**。若模型差了整整 100 倍，先查导出单位和 Model 的单位换算。单独放大门板，会让把手和参考点留在原来的位置。
3. 在 Scene 视图里选中柜体后按 `F` 聚焦。绕到有把手的一面，稍微从侧上方看，给门打开的一侧留出画面。再在 Hierarchy 选中 **Main Camera**，用 **GameObject → Align With View** 将相机移到当前观察位置。切至 Game 标签页，应当看见关着的柜门。

## 给柜门、灯和时间各留一个入口

在 `Assets` 新建 C# 脚本，文件名必须是 `CabinetDoor.cs`。用下面的内容替换文件，保存，等编辑器编译结束。把脚本拖到 Hierarchy 中的柜体实例根上。Inspector 会出现三个 Transform 槽，把**同一个场景实例**中的三个同名节点拖到对应槽位。

```csharp
using UnityEngine;

public class CabinetDoor : MonoBehaviour
{
    public Transform hinge, closedTip, openTip;
    Quaternion closedPose, openPose;
    bool opened;

    void Awake()
    {
        // 两个端点都换算到柜体的坐标系，整柜转向后仍能算出开门角度。
        Transform frame = hinge.parent;
        Vector3 start = frame.InverseTransformPoint(closedTip.position) - hinge.localPosition;
        Vector3 end = frame.InverseTransformPoint(openTip.position) - hinge.localPosition;
        closedPose = hinge.localRotation;
        openPose = Quaternion.FromToRotation(start, end) * closedPose;
    }

    public void SetOpen(bool open)
    {
        opened = open;
        // 每次直接取已保存的姿态，多次点击也不会越转越远。
        hinge.localRotation = open ? openPose : closedPose;
    }

    void OnGUI()
    {
        if (GUI.Button(new Rect(16, 16, 120, 36), opened ? "Close" : "Open"))
            SetOpen(!opened);
    }
}
```

按 **Play**，在 **Game** 页点击左上角 **Open**。门应当向外打开，把手靠近原本位于柜前的目标点。再点 **Close**，门回到关门位置。反复开合几次，搁板不应跟着转。退出 Play 模式后，把配好脚本的场景实例拖回 `Assets`；编辑器询问时选 **Prefab Variant**，以后便能把这套绑定一起放进其他场景。

为什么要多放两个空对象？Blender 场景以 Z 为上，Unity 场景以 Y 为上，导入后物体的局部轴还可能带着转换旋转。这里让 `ClosedTip` 和 `OpenTip` 描述同一门尖的起止位置。两点到门轴都是 **0.8 m**，两条方向互相垂直。`FromToRotation` 计算从关门方向到开门方向的旋转。计算前把两个世界坐标都换成门轴父节点的坐标，柜子即使在场景里转了个方向，这个角度仍然有效。每次点击都从保存的关门姿态取值，开合次数不会累加到角度上。[Unity 的 FromToRotation](https://docs.unity3d.com/2022.3/Documentation/ScriptReference/Quaternion.FromToRotation.html)

如果按钮出现、画面却没动，先在 Play 模式点按钮，看 `Hinge` 的 Inspector 中 Rotation 是否变化。数值变化而门不动，检查 `Door` 的父节点；门和搁板一起动，检查是不是把根节点拖进了 Hinge 槽；门能动但相机里看不到，回到 Scene 视图从侧面观察。这样每一步都能缩小出错的范围。

天演原样件的柜体上固定着导轨和插卡，观察窗、把手和门灯则跟门一起转。门的开合、两盏灯的状态和样本时间分别绑定。在练习柜上也可以试试，把一块小立方体挂在 `Hinge` 下当作门灯，再把另一块挂在柜体根节点上。把门打开，只有门上的小块会动。以后给它们接入亮灭状态时，位置仍由各自的父节点决定。
