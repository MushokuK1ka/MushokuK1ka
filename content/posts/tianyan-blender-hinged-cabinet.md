---
title: "用 Blender 做一扇能在 Unity 里打开的柜门"
date: "2026-11-28"
description: "从测控柜样件出发，沿着铰链、材质和 Prefab 检查一次完整的模型导入。"
---

天演的第一个三维样件是一台测控柜。隔着门上的透明窗，可以看见里面的五块插卡。打开门，观察窗、把手和门上的灯都应随门移动，插卡和导轨留在原处。这个动作把一张效果图里看不出来的问题都摆了出来：哪些零件是一组？绕哪里转？从 Blender 导到 Unity 以后，这些关系还在吗？

## 先决定哪些零件一起动

参考照片能看清插卡数量、面板颜色和端子的布局，但照片里没有标尺。样件据此安排零件的位置，柜体尺寸按比例估算。建模时统一用米，面板尺寸用毫米显示；在场景中摆放整台柜子时，只移动柜体根节点。

门的转轴放在一侧铰链的轴线上。如果把轴放在门板中心，开门时把手和铰链会一起绕门心画圆，靠铰链的一侧就会穿进柜体。项目在 Blender 里放了一个没有网格的空对象作为门轴，再把会随门转动的部件挂在它下面。

<figure class="project-diagram door-pivot-demo">
<figcaption>从上方看，门沿哪条弧线打开？</figcaption>
<div class="pivot-pair">
<div class="pivot-panel"><strong>绕铰链转</strong><div class="pivot-stage" aria-hidden="true"><span class="pivot-shell"></span><span class="pivot-leaf"></span><span class="pivot-pin"></span></div></div>
<div class="pivot-panel pivot-panel-middle"><strong>绕门心转</strong><div class="pivot-stage" aria-hidden="true"><span class="pivot-shell"></span><span class="pivot-leaf"></span><span class="pivot-pin"></span></div></div>
</div>
<p class="pivot-legend">空心圆是固定铰链，小方块是门板原本贴着铰链的一端。斜纹区域表示柜内空间。</p>
<p class="pivot-reading">开门 45° 时，左图的小方块仍在铰链里；右图的小方块已经离开铰链，转进柜内。</p>
</figure>

<figure class="project-diagram" data-layout="fork" aria-label="测控柜模型中各部件的运动关系">
<figcaption>同一台柜子，按运动关系拆成两支</figcaption>
<ol>
<li><strong>柜体根节点</strong>　移动整机时，两支随柜体一起移动。</li>
<li><strong>固定支</strong>　柜壳、导轨和插卡固定在柜内。开门时它们留在原位。</li>
<li><strong>转动支</strong>　铰链轴带动门板、观察窗、把手和门灯。铰链所在的轴线保持原位，把手绕轴画弧。</li>
</ol>
</figure>

## 把层级一起交给引擎

源文件保存关门和开门两种姿态。导出 FBX 时选中设备根和子对象，保留网格与空对象，采用关门姿态；摄影棚、灯光和制作参考图留在 Blender。空对象本身不会出现在画面里，但如果导出时把它过滤掉，门的旋转中心也就丢了。

FBX 先在空白 Blender 场景里重新导入。把同名部件的外包尺寸和位置与源文件逐一比较，可以发现单位变动、漏件和层级错位。接下来还要在实际使用的引擎里开一次门。Blender 用 Z 轴向上，团结编辑器里的场景用 Y 轴向上，静止时外观正确并不能说明旋转方向也正确。观察贴近铰链的一边是否留在原处，再看把手是否向柜外移动，就能判断轴的位置和开门方向。

## 给柜门、灯和时间各留一个入口

Prefab 是引擎中可以反复放入场景的对象模板。这个样件把门轴、两盏灯的渲染组件和一份离线样本表分别绑定到模板上。启动时，脚本保存柜门当时的旋转值。之后每次开门都先回到这个基准，再旋转到打开角度；连续操作时，角度不会越加越大。

门的位置、灯的亮灭和仪表的读数分开保存。拖动回放时间时，界面重新从样本表取数。按开门按钮只改变门轴。检查这两个动作是否混在一起，有一个简单办法：停在同一帧，记下读数与灯态，打开门再关上。画面里应该只有门的位置改变。样件在团结编辑器的 Play Mode 里做过这项检查，也实际倒拖了时间条，观察读数回到较早样本。

这套拆分后来用于其余四款设备。电表的透明端盖、控制器和逆变器的检修门各自有转轴，显示内容和灯态可以单独更新。看起来相似的两个面板，一个可能装在门上，另一个可能固定在机壳上。建模时先问一句“开盖时它要跟谁走”，比导出后再修脚本更直接。
