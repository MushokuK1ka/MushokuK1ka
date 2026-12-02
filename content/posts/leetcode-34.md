---
title: "leetcode34:在排序数组中查找元素的第一个和最后一个位置"
date: "2026-10-26"
description: "分别用两次二分查找确定目标值的左右边界。"
---

<details class="problem-statement">
<summary>题面与示例（3 组）</summary>
<p>给定非递减的整数数组 <code>nums</code> 和整数 <code>target</code>。数组中允许有重复值。请返回 <code>[起点, 终点]</code>，分别是目标第一次和最后一次出现的下标，下标从 0 开始。只出现一次时，两个下标相同。</p>
<p>若数组为空或目标没有出现，返回 <code>[-1, -1]</code>。整个查找须在 O(log n) 时间内完成。</p>
<p><strong>数据范围</strong>　数组长度为 0–10⁵，元素与目标均在 −10⁹ 至 10⁹ 之间。</p>
<p><strong>示例 1</strong></p>
<pre><code>输入
nums = [5, 7, 7, 8, 8, 10], target = 8
输出
[3, 4]</code></pre>
<p>两个 8 连续出现在下标 3 和 4。</p>
<p><strong>示例 2</strong></p>
<pre><code>输入
nums = [5, 7, 7, 8, 8, 10], target = 6
输出
[-1, -1]</code></pre>
<p>6 没有出现，两个端点都用 −1 表示。</p>
<p><strong>示例 3</strong></p>
<pre><code>输入
nums = [], target = 0
输出
[-1, -1]</code></pre>
<p>数组为空，没有可返回的下标。</p>
<p><a href="https://leetcode.cn/problems/find-first-and-last-position-of-element-in-sorted-array/description/">题目来源：力扣 34 · 在排序数组中查找元素的第一个和最后一个位置</a></p>
</details>

## 解题思路

在 `[5, 7, 7, 8, 8, 10]` 里命中一个 8 以后，向两侧逐个找当然可行，但如果整条数组都是 8，代价就到了 O(n)。我想保留二分，并把停止条件说得更具体：找左端时，命中的元素左邻已经不同，或者它本身就是数组第一个元素，便可以立即返回。找右端时检查右邻。

<figure class="algorithm-trace">
<figcaption>找到一个 8 之后，还要看哪一边？</figcaption>
<ol>
  <li>
  <div class="trace-visual" aria-hidden="true">
    <div class="trace-band"><span class="trace-label">下标 0–5</span><div class="trace-cells"><span>5</span><span>7</span><strong>7</strong><span>8</span><span>8</span><span>10</span></div></div>
  </div>
  <p>找左边界。第一次的中点是下标 2，值为 7，小于 8，接下来只查下标 3 到 5。</p>
  </li>
  <li>
  <div class="trace-visual" aria-hidden="true">
    <div class="trace-band"><span class="trace-label">查左边界</span><div class="trace-cells"><i>5</i><i>7</i><i>7</i><span>8</span><strong>8</strong><span>10</span></div></div>
  </div>
  <p>新的中点是下标 4 的 8，它的左邻也是 8。继续向左找。</p>
  </li>
  <li>
  <div class="trace-visual" aria-hidden="true">
    <div class="trace-band"><span class="trace-label">查左边界</span><div class="trace-cells"><i>5</i><i>7</i><i>7</i><strong>8</strong><i>8</i><i>10</i></div></div>
  </div>
  <p>在下标 3 再次命中 8。它的左邻是 7，因此左边界为 3。</p>
  </li>
  <li>
  <div class="trace-visual" aria-hidden="true">
    <div class="trace-band"><span class="trace-label">查右边界</span><div class="trace-cells"><i>5</i><i>7</i><i>7</i><span>8</span><strong>8</strong><span>10</span></div></div>
    <div class="trace-band"><span class="trace-label">首尾下标</span><div class="trace-cells"><span>3</span><strong>4</strong></div></div>
  </div>
  <p>重新查右边界。同样先跳过 7，再命中下标 4。它的右邻是 10，可以返回 4，最终得到区间 [3, 4]。</p>
  </li>
</ol>
</figure>

```python
def search_range(a, target):
    def edge(left_edge):
        lo, hi = 0, len(a) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            if a[mid] < target:
                lo = mid + 1
            elif a[mid] > target:
                hi = mid - 1
            elif left_edge:
                if mid == 0 or a[mid - 1] != target:
                    return mid
                hi = mid - 1
            else:
                if mid == len(a) - 1 or a[mid + 1] != target:
                    return mid
                lo = mid + 1
        return -1
    return [edge(True), edge(False)]
```

这是当时特意想拿去测试的写法。它在碰到边界时能提前结束，每轮会多做一次邻居判断。两趟二分的最坏时间仍是 O(log n)。
