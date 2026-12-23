# -*- coding: utf-8 -*-
"""生成当前动作对比画廊：已接入动作显示鲸鱼皮肤 vs 原版；未接入动作左侧鲸鱼皮肤留空待补，右侧展示原版。"""
import os, json, html

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OUT = os.path.join(ROOT, "work", "preview_all", "gallery.html")
ORIG_REC = os.path.join(ROOT, "work", "preview_orig", "records.json")

CURRENT = [
    ("bury", "bury · 挖掘（1.gif）", [
        ("bury_dupe.webp", "../preview_orig/bury/bury_dupe.webp", "bury · 挖掘", "1.gif · 30帧@10fps · working_pre（白边闪烁已修复）"),
    ]),
    ("climb", "climb · 爬梯（2.gif）", [
        ("climb_up.webp", "../preview_orig/climb/climb_slow__p1.webp", "climb · 上爬", "2.gif · 30帧@10fps · ladder_ladder_0_1_loop"),
        ("climb_down.webp", "../preview_orig/climb/climb_slow__p3.webp", "climb · 下爬（2.gif 反向）", "2.gif 反向 · 30帧@10fps · ladder_ladder_0_-1_loop"),
    ]),
    ("idle", "idle · 待机（3.gif + 5.gif#6）", [
        ("idle_default.webp", "../preview_orig/idles/idles_default__p1.webp", "idle · 地面待机", "3.gif · 30帧@10fps · idle_default / idle_pst / idle_emote"),
        ("idle_ladder.webp", "../preview_current/vanilla/idle_ladder.webp", "ladder_idle · 梯子上待机", "5.gif 第6帧 · 静态1帧 · ladder_idle / ladder_idle_pst"),
        ("idle_pole.webp", "../preview_current/vanilla/idle_pole.webp", "pole_idle · 滑竿上待机", "5.gif 第6帧 · 静态1帧 · pole_idle / pole_idle_pst"),
    ]),
    ("walk", "walk · 走路（4.gif）", [
        ("walk.webp", "../preview_current/vanilla/walk.webp", "walk · 走路（左右方向已修正）", "4.gif 水平镜像 · 30帧@10fps · floor_floor_1_0_pre/loop/pst"),
    ]),
    ("pole", "pole · 滑竿（5.gif）", [
        ("pole_jump.webp", "../preview_current/vanilla/pole_jump.webp", "pole · 跳上滑竿", "5.gif 0-11帧 · floor_pole_* 共9个clip"),
        ("pole_up.webp", "../preview_current/vanilla/pole_up.webp", "pole · 上爬滑竿", "5.gif 12-21帧 · pole_pole_0_1_pre/loop/pst"),
        ("pole_down.webp", "../preview_current/vanilla/pole_down.webp", "pole · 下滑", "5.gif 22-29帧 · pole_pole_0_-1_pre/loop/pst"),
    ]),
]

BUILD_ITEMS = [
    ("build_fwd", "向前建造 · whale_build_fwd_loop", "建造_向前.gif · extra4 · 30帧@10fps · 含 snapTo_rgtHand 手部挂点"),
    ("build_up", "向上建造 · whale_build_up_loop", "建造_向上.gif（新素材）· extra5 · 30帧@10fps · 含 snapTo_rgtHand 手部挂点 · 斜上方向复用此动作"),
    ("build_dn", "向下建造 · whale_build_dn_loop", "建造_向下.gif（新素材）· extra5 · 30帧@10fps · 含 snapTo_rgtHand 手部挂点 · 斜下方向复用此动作"),
    ("harvest", "收获 · whale_harvest_loop", "收获.gif · extra4 · 30帧@16fps · 已补 snapTo_rgtHand 手部挂点并校准脚底"),
]

# 旧画廊已渲染过原版、但当前尚未接入鲸鱼皮肤的动作（按 cat 分组）
SKIP_ORIG = {"anim_bury_dupe_anim", "anim_climb_slow_anim"}

CAT_TITLES = {
    "construction": "construction · 建造 / 挖掘",
    "dead": "dead · 死亡",
    "eat": "eat · 进食",
    "emotes": "emotes · 表情 / 情绪",
    "equip": "equip · 穿装备",
    "generic": "generic · 对话 / 反应",
    "healing": "healing · 治疗 / 睡觉",
    "highfive": "highfive · 击掌",
    "idle": "idle · 其它待机变体",
    "idle_more": "idle · 其它待机变体",
    "loco": "loco · 移动 / 翻越 / 管道",
    "loco_left": "loco · 向左翻越 / 跳跃镜像验证（同一 clip + FlipX）",
    "jump": "jump · 平地跳跃（左右 / 上下，逐 clip + 向左镜像）",
    "jump_ladder": "jump · 梯子 / 消防杆抓握衔接（侧面抓杆 + 背面爬梯 + 向左镜像）",
    "jump_tube": "jump · 管道内转弯（背面漂浮图随原版旋转）",
    "react": "react · 起床伸懒腰",
    "rest": "rest · 休息床睡觉",
    "sleep": "sleep · 床铺睡觉（上床 / 睡着 / 下床）",
    "tube": "tube · 进入运载管道",
    "build": "build · 远程建造 / 收获（多方向）",
    "swim": "swim · 游泳 / 跳水入水 / 出水翻墙",
    "interact": "interact · 交互（机器 / 厕所 / 吃饭 / 跳舞 / 街机 / 地质调谐仪）",
}

SWIM_CLIPS = [
    ("treading_loop", "水中踩水待机", "踩水.gif · 竖直漂浮划水 · extra4"),
    ("shallow_treading_loop", "浅水踩水", "踩水.gif · 浅水区竖直漂浮 · extra4"),
    ("shallow_swim_1_0_loop", "浅水游动", "游泳.gif · 水平划水 · extra4"),
    ("swim_swim_1_0_loop", "水平游泳", "游泳.gif · 头朝右水平划水 · extra4"),
    ("swim_swim_1_1_loop", "向右上斜游", "游泳.gif · 逆时针旋转45° · extra4"),
    ("swim_swim_1_-1_loop", "向右下斜游", "游泳.gif · 顺时针旋转45° · extra4"),
    ("swim_swim_0_1_loop", "向上游", "游泳.gif · 逆时针旋转90° · extra4"),
    ("swim_swim_0_-1_loop", "向下游", "游泳.gif · 顺时针旋转90° · extra4"),
    ("horizontal_trans_swim_1_1", "水平→右上斜游衔接", "游泳.gif · 逐帧旋转 0→-45° · extra4"),
    ("horizontal_trans_swim_1_-1", "水平→右下斜游衔接", "游泳.gif · 逐帧旋转 0→+45° · extra4"),
    ("horizontal_trans_swim_0_1", "水平→向上游衔接", "游泳.gif · 逐帧旋转 0→-90° · extra4"),
    ("horizontal_trans_swim_0_-1", "水平→向下游衔接", "游泳.gif · 逐帧旋转 0→+90° · extra4"),
    ("up_trans_swim_1_0", "向上→水平游衔接", "游泳.gif · 逐帧旋转 -90→0° · extra4"),
    ("down_trans_swim_1_0", "向下→水平游衔接", "游泳.gif · 逐帧旋转 +90→0° · extra4"),
    ("up_diagonal_trans_swim_1_0", "右上斜→水平游衔接", "游泳.gif · 逐帧旋转 -45→0° · extra4"),
    ("down_diagonal_trans_swim_1_0", "右下斜→水平游衔接", "游泳.gif · 逐帧旋转 +45→0° · extra4"),
    ("treading_trans_swim_1_0", "踩水→水平游衔接", "游泳.gif · 水平过渡 · extra4"),
    ("floor_swim_1_-1", "地面→跃入水中", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
    ("floor_swim_1_-2", "高地面→跃入水中", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
    ("floor_swim_1_0", "地面→入水", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
    ("floor_swim_0_1", "水中→上浮", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
    ("swim_floor_1_1", "水中→翻上地面", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
    ("swim_floor_1_2", "水中→翻上高地面", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
    ("swim_floor_1_0", "水中→爬出地面", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
    ("ladder_swim_0_0", "梯子→入水", "爬梯.gif · 复用 extra3 爬梯 + 原版逐帧根位移"),
    ("swim_ladder_0_0", "水中→上梯", "爬梯.gif · 复用 extra3 爬梯 + 原版逐帧根位移"),
    ("pole_swim_0_0", "消防杆→入水", "爬梯.gif · 复用 extra3 爬梯 + 原版逐帧根位移"),
    ("swim_pole_0_0", "水中→上消防杆", "爬梯.gif · 复用 extra3 爬梯 + 原版逐帧根位移"),
    ("tube_swim_0_-1", "运载管道→落水", "翻越.gif · 复用 extra3 侧面翻越 + 原版逐帧根位移"),
]

CAT_NOTES = {
    "build": "远程建造按目标相对方向分组：正前用向前素材，斜上 / 正上统一复用正上素材，斜下 / 正下统一复用正下素材，运行时由 workable.GetTargetPoint() 算出的方向角自动切换；动作已补回 snapTo_rgtHand 手部挂点，游戏内 BuildEffect 激光连线可正常出现。正上 / 正下已换用最新下载素材并重新校准脚底落地；收获动作也已补挂点。本区直接渲染当前部署包中的循环帧，左侧为鲸鱼皮肤。",
    "swim": "新增 anim_loco_swim（全部 57 个 clip）鲸鱼游泳替换：踩水待机/浅水踩水用 踩水.gif；水平游泳用 游泳.gif，斜向/向上/向下的循环把 游泳.gif 按目标方向旋转（右上逆时针45°、右下顺时针45°、上逆时针90°、下顺时针90°）；转向衔接 *_trans_swim_* 则按“来源方向→目标方向”逐帧线性旋转，转弯开始接上原游向、结束对齐新游向；跳水入水/出水翻上地面/出管道落水复用 extra3 已有的侧面 翻越.gif 帧，水中上下梯子/消防杆复用 extra3 已有的 爬梯.gif 帧，并按原版各 clip 帧数重采样、写入原版逐帧 snapto_pivot 根位移。运行时通过 skin_anim_map.txt 的 extra4=anim_loco_swim_kanim 挂接。",
    "interact": "交互动作按用途拆分：吃饭=吃饭/坐着吃 GIF；一般工业机器操作=操作机器.gif（背身侧面）；跳舞=开心.gif；打游戏/街机=操作机器.gif；地质调谐仪=操作机器.gif 人物 + 逐帧保留原版烧杯/药剂/液滴道具；上厕所=上厕所.gif（正面，烘焙偏移到原点右侧）。各类 clip 在 extra1 里使用专属前缀，运行时由 Play 前缀按当前激活的原版交互动画文件重定向。",
    "loco": "原版 loco 只保存向右的动画 clip（x≥0），向左翻越/攀爬/跳下由游戏运行时对同一 clip 做 FlipX 镜像并同时取反根位移 x，因此下面每个鲸鱼 clip 同时覆盖左、右两个方向；向下/向上/跳跃的 clip（floor_floor_2_-1、climb_down_2_-1、floor_floor_2_1、floor_floor_1_-2、floor_floor_1_2、floor_floor_0_1、floor_floor_0_-1 等）均在 extra3 中。页面末尾的 loco_tube 为管道内移动，鲸鱼侧统一使用“进入运载管道.gif”的背面静态帧，保留原版逐 clip 帧数与脚下原点根位移，并按原版每帧躯干旋转矩阵旋转贴图，水平/斜向/向下管道中会随方向转动。每张鲸鱼卡已按原版整页的 clip 顺序拼接渲染。",
    "loco_left": "把 p3–p7 整页做水平镜像，模拟游戏内向左时同一 clip + FlipX 的效果（向左跳、左下跳、左上跳、左下翻墙、上下原地跳）。",
    "jump": "平地跳跃/翻越已还原为 翻越.gif（extra3，正向 + 向左镜像），共 10 个 clip，运行时按原版 snapto_pivot 曲线推进位移；每段同时给出基础朝向与向左镜像版。",
    "jump_ladder": "梯子/消防杆衔接分两类素材（都在 extra4）：① 纯梯子或梯/杆之间的跳跃改用 抓杆过渡_站到背爬.gif（正面站立→转身→完全背面爬梯循环，腿/身体有起伏），终点为梯子/杆时收在背面抓握姿势；梯子→平地则倒放，收尾为正面站立。② 地面↔消防杆、以及地面→梯子的横向移动仍用 抓杆过渡_站到抓.gif（侧背面抓杆、头侧着）。两类均已镜像为原版基础朝向朝右，向左由游戏 FlipX 自动镜像；按原版各 clip 帧数重采样，运行时按原版 snapto_pivot 曲线推进位移。",
    "jump_tube": "6 个管道转弯 clip（tube_tube_1_1_y/x、1_-1_y/x、-1_1_y、-1_-1_y）不再用跳跃动画，改为复用 进入运载管道.gif 第15帧背面漂浮图（放在 extra3，与 loco_tube 同一个静态符号），按原版 anim_loco_tube_anim 的逐帧 snapto_pivot 根位移 + 每帧 torso 旋转矩阵驱动，随管道方向拐弯。",
    "sleep": "床铺睡觉（anim_sleep_bed / anim_rest_bed / anim_sleep_bed_pacify）：working_pre 与 hat_pre = 上床.gif（extra4），working_loop = 睡觉.gif（extra1），working_pst 与 hat_pst = 下床.gif（extra4）。原版文件里 peaceful_loop / bad_loop / interrupt / trans_* 等状态当前 Sleepable 不会播放，因此左侧显示待补。",
    "rest": "休息床（anim_rest_bed）：working_pre / working_loop / working_pst 与普通床铺共用 上床.gif / 睡觉.gif / 下床.gif。",
    "react": "起床伸懒腰（anim_react_morning_stretch）：新增 伸懒腰.gif（闭眼打哈欠→举臂伸展→恢复站立），放在 extra4；EmoteChore 播放 react 且当前覆写包含起床伸懒腰动画时重定向到 whale_stretch_react。",
}

JUMP_ZH = [
    ("floor_floor_2_0", "跳过一格"),
    ("floor_floor_2_-1", "跃下翻越"),
    ("climb_down_2_-1", "向下攀两格（翻墙）"),
    ("floor_floor_2_1", "翻上两格（翻墙）"),
    ("floor_floor_1_-2", "下跳两格"),
    ("floor_floor_1_-1", "下一格"),
    ("floor_floor_1_2", "上跳两格"),
    ("floor_floor_1_1", "上一格"),
    ("floor_floor_0_1", "原地跳上一格"),
    ("floor_floor_0_-1", "原地跳下一格"),
]

LADDER_JUMP_ZH = [
    ("floor_ladder_0_0", "地面→梯子（原地抓梯）"),
    ("ladder_floor_0_0", "梯子→地面（原地松手）"),
    ("floor_ladder_0_1", "地面→梯子（上）"),
    ("floor_ladder_0_-1", "地面→梯子（下）"),
    ("ladder_floor_0_1", "梯子→地面（上）"),
    ("ladder_floor_0_-1", "梯子→地面（下）"),
    ("floor_ladder_1_0", "地面→梯子（横移 1 格）"),
    ("floor_ladder_1_-1", "地面→梯子（斜下）"),
    ("ladder_floor_1_1", "梯子→地面（斜上）"),
    ("ladder_floor_1_0", "梯子→地面 1"),
    ("floor_ladder_1_1", "地面→梯子（斜上）"),
    ("ladder_floor_1_-1", "梯子→地面（斜下）"),
    ("ladder_ladder_1_0", "梯子→梯子 1（背面跳）"),
    ("ladder_ladder_2_0", "梯子→梯子 2（背面跳）"),
    ("ladder_floor_2_1", "梯子→高地面 1"),
    ("ladder_floor_2_0", "梯子→高地面 2"),
    ("ladder_floor_2_-1", "梯子→低地面 1"),
    ("floor_ladder_2_1", "高地面→梯子 1"),
    ("floor_ladder_2_0", "高地面→梯子 2"),
    ("floor_ladder_2_-1", "低地面→梯子"),
    ("pole_pole_1_0", "消防杆→消防杆 1（背面跳）"),
    ("pole_pole_2_0", "消防杆→消防杆 2（背面跳）"),
    ("pole_ladder_1_0", "消防杆→梯子 1（背面跳）"),
    ("pole_ladder_2_0", "消防杆→梯子 2（背面跳）"),
    ("ladder_pole_1_0", "梯子→消防杆 1（背面跳）"),
    ("ladder_pole_2_0", "梯子→消防杆 2（背面跳）"),
    ("pole_ladder_0_1", "消防杆→梯子（上跳·背面跳）"),
    ("pole_ladder_0_-1", "消防杆→梯子（下跳·背面跳）"),
    ("ladder_pole_0_1", "梯子→消防杆（上跳·背面跳）"),
    ("ladder_pole_0_-1", "梯子→消防杆（下跳·背面跳）"),
]

TUBE_JUMP_ZH = [
    ("tube_tube_1_1_y", "管道斜上 1（Y）"),
    ("tube_tube_1_1_x", "管道斜上 1（X）"),
    ("tube_tube_1_-1_y", "管道斜下 1（Y）"),
    ("tube_tube_1_-1_x", "管道斜下 1（X）"),
    ("tube_tube_-1_1_y", "管道斜上 2（Y，镜像）"),
    ("tube_tube_-1_-1_y", "管道斜下 2（Y，镜像）"),
]

# clip 名中文说明（pre = 起手/前摇，pst = 收尾/后摇，loop = 循环）
CLI_ZH = {
    # 搬运 / 建造
    "pickup_pre": "拾取·起手",
    "pickup_pst": "拾取·收尾",
    "place_pre": "放置·起手",
    "place_pst": "放置·收尾",
    "ladder_pickup_pre": "梯上拾取·起手",
    "ladder_pickup_pst": "梯上拾取·收尾",
    "ladder_place_pre": "梯上放置·起手",
    "ladder_place_pst": "梯上放置·收尾",
    "build_in_place_pre": "原地建造·起手",
    "build_in_place_pst": "原地建造·收尾",
    "build_in_place_loop": "原地建造·循环",
    "react_pre": "受惊反应·起手",
    # 挖掘：地面
    "dig_fwd_pre": "向前挖掘·起手",
    "dig_fwd_pst": "向前挖掘·收尾",
    "dig_fwd_loop": "向前挖掘·循环",
    "dig_up_pre": "向上挖掘·起手",
    "dig_up_pst": "向上挖掘·收尾",
    "dig_up_loop": "向上挖掘·循环",
    "dig_dn_pre": "向下挖掘·起手",
    "dig_dn_pst": "向下挖掘·收尾",
    "dig_dn_loop": "向下挖掘·循环",
    "dig_diag_up_pre": "斜向上挖掘·起手",
    "dig_diag_up_pst": "斜向上挖掘·收尾",
    "dig_diag_up_loop": "斜向上挖掘·循环",
    "dig_diag_dn_pre": "斜向下挖掘·起手",
    "dig_diag_dn_pst": "斜向下挖掘·收尾",
    "dig_diag_dn_loop": "斜向下挖掘·循环",
    # 挖掘：梯子上
    "ladder_dig_pre": "梯上向前挖掘·起手",
    "ladder_dig_pst": "梯上向前挖掘·收尾",
    "ladder_dig_up_pre": "梯上向上挖掘·起手",
    "ladder_dig_up_pst": "梯上向上挖掘·收尾",
    "ladder_dig_dn_pre": "梯上向下挖掘·起手",
    "ladder_dig_dn_pst": "梯上向下挖掘·收尾",
    "ladder_dig_diag_up_pre": "梯上斜向上挖掘·起手",
    "ladder_dig_diag_up_pst": "梯上斜向上挖掘·收尾",
    "ladder_dig_diag_dn_pre": "梯上斜向下挖掘·起手",
    "ladder_dig_diag_dn_pst": "梯上斜向下挖掘·收尾",
    "ladder_dig_loop": "梯上向前挖掘·循环",
    "ladder_dig_up_loop": "梯上向上挖掘·循环",
    "ladder_dig_dn_loop": "梯上向下挖掘·循环",
    "ladder_dig_loop_diag_up": "梯上斜向上挖掘·循环",
    "ladder_dig_loop_diag_dn": "梯上斜向下挖掘·循环",
    # 通用
    "react": "起床伸懒腰",
    "working_pre": "工作·起手",
    "working_loop": "工作·循环",
    "working_pst": "工作·收尾",
    "working_loop_one_p": "街机一人游玩·循环",
    "working_loop_two_p": "街机二人游玩·循环",
    "idle": "待机",
    "idle_pre": "待机·起手",
    "idle_default": "待机·默认",
    "idle_pst": "待机·收尾",
    # 进食 / 餐桌
    "hat_pre": "戴帽·起手",
    "hat_pst": "戴帽·收尾",
    "salt_pre": "撒盐调味·起手",
    "salt_loop": "撒盐调味·循环",
    "salt_pst": "撒盐调味·收尾",
    "salt_hat_pre": "撒盐调味（戴帽）·起手",
    "salt_hat_loop": "撒盐调味（戴帽）·循环",
    "salt_hat_pst": "撒盐调味（戴帽）·收尾",
    "convo_loop_01": "餐桌闲聊·循环 01",
    "convo_loop_02": "餐桌闲聊·循环 02",
    "convo_loop_03": "餐桌闲聊·循环 03",
    "convo_loop_04": "餐桌闲聊·循环 04",
    # 对话 / 情绪
    "warm_default": "取暖待机",
    "emote_depressed": "沮丧表情",
    "fatigue_pre": "困倦·起手",
    "fatigue_loop": "困倦·循环",
    "fatigue_pst": "困倦·收尾",
    "ladder_fatigue_pre": "梯上困倦·起手",
    "ladder_fatigue_loop": "梯上困倦·循环",
    "ladder_fatigue_pst": "梯上困倦·收尾",
    "kick_pre": "踢·起手",
    "kick_loop": "踢·循环",
    "kick_pst": "踢·收尾",
    "break_pre": "破坏·起手",
    "break_loop_punch": "破坏·循环（拳打）",
    "break_loop_kick": "破坏·循环（脚踢）",
    "break_pst": "破坏·收尾",
    "fetal_pre": "蜷缩·起手",
    "fetal_loop": "蜷缩·循环",
    "fetal_pst": "蜷缩·收尾",
    "breathe_pre": "深呼吸·起手",
    "breathe_loop": "深呼吸·循环",
    "breathe_pst": "深呼吸·收尾",
    "ladder_breathe_pre": "梯上深呼吸·起手",
    "ladder_breathe_loop": "梯上深呼吸·循环",
    "ladder_breathe_pst": "梯上深呼吸·收尾",
    "entombed_floor": "被掩埋·地面",
    "entombed_ceiling": "被掩埋·顶部",
    "entombed_total": "被完全掩埋",
    "swim_breathe_loop": "游泳换气·循环",
    "happy1": "开心表情 1",
    "happy2": "开心表情 2",
    "happy3": "开心表情 3",
    "happy4": "开心表情 4",
    "happy5": "开心表情 5",
    "happy6": "开心表情 6",
    "happy7": "开心表情 7",
    "happy8": "开心表情 8",
    "unhappy1": "不开心表情 1",
    "unhappy2": "不开心表情 2",
    "unhappy3": "不开心表情 3",
    "unhappy4": "不开心表情 4",
    "unhappy5": "不开心表情 5",
    "unhappy6": "不开心表情 6",
    "unhappy7": "不开心表情 7",
    "unhappy8": "不开心表情 8",
    # 移动 / 翻越 / 运载管道
    "floor_floor_1_0_pre": "行走·起手",
    "floor_floor_1_0_loop": "行走·循环",
    "floor_floor_1_0_pst": "行走·收尾",
    "fall_pre": "下落·起手",
    "fall_loop": "下落·循环",
    "fall_pst": "落地·收尾",
    "fall_hard_pst": "高处落地·重收尾",
    "floor_floor_2_0": "跳过一格",
    "floor_floor_2_-1": "跃下翻越",
    "climb_down_2_-1": "向下攀两格（翻墙）",
    "floor_floor_2_1": "翻上两格（翻墙）",
    "floor_floor_1_-2": "下跳两格",
    "floor_floor_1_-1": "下一格",
    "floor_floor_1_2": "上跳两格",
    "floor_floor_1_1": "上一格",
    "floor_floor_0_1": "跳上一格",
    "floor_floor_0_-1": "跳下一格",
    "floor_ladder_0_0": "地面→梯子",
    "ladder_floor_0_0": "梯子→地面",
    "floor_ladder_0_1": "地面→梯子（上）",
    "ladder_floor_0_-1": "梯子→地面（下）",
    "floor_ladder_1_0": "地面→梯子 1",
    "floor_ladder_0_-1": "地面→梯子（下）",
    "ladder_floor_0_1": "梯子→地面（上）",
    "floor_ladder_1_-1": "地面→梯子 2",
    "ladder_floor_1_1": "梯子→地面 2",
    "ladder_floor_1_0": "梯子→地面 3",
    "floor_ladder_1_1": "地面→梯子 3",
    "ladder_floor_1_-1": "梯子→地面 4",
    "ladder_ladder_1_0": "梯子换向 1",
    "ladder_ladder_2_0": "梯子换向 2",
    "ladder_floor_2_1": "梯子→高地面 1",
    "ladder_floor_2_0": "梯子→高地面 2",
    "ladder_floor_2_-1": "梯子→低地面 1",
    "floor_ladder_2_1": "高地面→梯子 1",
    "floor_ladder_2_0": "高地面→梯子 2",
    "floor_ladder_2_-1": "低地面→梯子",
    "ladder_ladder_0_1_pre": "梯上爬·起手",
    "ladder_ladder_0_1_loop": "梯上爬·循环",
    "ladder_ladder_0_1_pst": "梯上爬·收尾",
    "ladder_ladder_0_-1_pre": "梯下爬·起手",
    "ladder_ladder_0_-1_loop": "梯下爬·循环",
    "ladder_ladder_0_-1_pst": "梯下爬·收尾",
    "wax": "给管道上蜡",
    # 击掌 / 死亡
    "high_five_l": "击掌·左手",
    "high_five_r": "击掌·右手",
    "death_freeze_trans": "冻死·过渡",
    "death_suffocation": "窒息死亡",
    "dead_on_back": "仰面倒地死亡",
}

def anno_clips(clips):
    return " + ".join(f"{c}（{CLI_ZH[c]}）" if c in CLI_ZH else c for c in clips)

recs = json.load(open(ORIG_REC, encoding="utf-8"))
CARD_MAP_PATH = os.path.join(ROOT, "work", "gemini_gifs", "card_map.json")
card_map = json.load(open(CARD_MAP_PATH, encoding="utf-8")) if os.path.exists(CARD_MAP_PATH) else {}
missing = {}
for r in recs:
    if not r.get("ok") or not r.get("files"):
        continue
    if r["name"] in SKIP_ORIG:
        continue
    cat = r.get("cat", "other")
    if cat in ("interacts", "use"):
        cat = "interact"
    missing.setdefault(cat, []).append(r)
for cat in missing:
    missing[cat].sort(key=lambda r: r["name"])

cards = []
nav = []
stat_cards = 0
stat_real = 0

def add_section(cat, heading, items):
    global stat_cards, stat_real
    nav.append(f'<a href="#{html.escape(cat)}">{html.escape(heading.split(" · ")[0] + " " + heading.split(" · ")[1].split("（")[0])}({len(items)})</a>')
    cards.append(f'<h2 id="{html.escape(cat)}" data-cat="{html.escape(cat)}">{html.escape(heading)} <span class="cnt">（{len(items)} 段）</span></h2>')
    if CAT_NOTES.get(cat):
        cards.append(f'<p class="sect-note">{html.escape(CAT_NOTES[cat])}</p>')
    cards.append('<div class="grid">')
    for it in items:
        stat_cards += 1
        if it[0] == "ours":
            _, ours, van, title, note = it
            stat_real += 1
            cards.append(
                f'<div class="card" data-cat="{html.escape(cat)}"><div class="pair">'
                f'<div class="pane m"><img loading="lazy" class="m" src="../preview_current/ours/{html.escape(ours)}" alt=""><span class="tag mtag">鲸鱼皮肤</span></div>'
                f'<div class="pane o"><img loading="lazy" class="o" src="{html.escape(van)}" alt=""><span class="tag otag">原版</span></div>'
                f'</div><div class="t">{html.escape(title)}</div><div class="s">{html.escape(note)}</div></div>')
        elif it[0] == "single":
            _, ours, title, note = it
            stat_real += 1
            cards.append(
                f'<div class="card single" data-cat="{html.escape(cat)}"><div class="pane single">'
                f'<img loading="lazy" class="m" src="../preview_current/ours/{html.escape(ours)}" alt=""><span class="tag mtag">鲸鱼皮肤</span></div>'
                f'<div class="t">{html.escape(title)}</div><div class="s">{html.escape(note)}</div></div>')
        else:
            _, van, title, note = it
            cards.append(
                f'<div class="card" data-cat="{html.escape(cat)}"><div class="pair">'
                f'<div class="pane m"><div class="noimg">鲸鱼皮肤<br>待补</div><span class="tag mtag">鲸鱼皮肤</span></div>'
                f'<div class="pane o"><img loading="lazy" class="o" src="../preview_orig/{html.escape(van)}" alt=""><span class="tag otag">原版</span></div>'
                f'</div><div class="t">{html.escape(title)}</div><div class="s">{html.escape(note)}</div></div>')
    cards.append("</div>")

for cat, heading, entries in CURRENT:
    items = [("ours",) + e for e in entries]
    add_section(cat, heading, items)

build_items = [("single", f"build/{kind}.webp", title, note) for kind, title, note in BUILD_ITEMS]
add_section("build", CAT_TITLES["build"], build_items)

swim_items = []
for clip, zh, note in SWIM_CLIPS:
    swim_items.append(("ours", f"swim/{clip}.webp", f"../preview_orig/swim/{clip}.webp",
                       f"{zh} · {clip}", note))
add_section("swim", CAT_TITLES["swim"], swim_items)

for cat in sorted(missing):
    key = "idle_more" if cat == "idle" else cat
    items = []
    for r in missing[cat]:
        name = r["name"]
        base = name[5:-5] if name.startswith("anim_") and name.endswith("_anim") else name
        for f in r["files"]:
            p = f["file"]
            pn = ""
            if "__p" in p:
                pn = " · " + p.split("__p")[-1][:-5]
            note = f'{f["frames"]}帧 · {anno_clips(f["clips"])}'
            mm = card_map.get(p)
            if mm:
                title = f'{mm["zh"]} · {base}{pn}'
                gif_note = " / ".join(mm.get("gifs") or [mm["zh"] + ".gif"])
                page_clips = mm.get("page_clips") or [mm["clip"]]
                note = f'{gif_note} · 整页 {len(page_clips)} 段clip {anno_clips(page_clips)}；' + note
                items.append(("ours", mm["ours"], "../preview_orig/" + p, title, note))
            else:
                items.append(("blank", p, base + pn, note))
    add_section(key, CAT_TITLES.get(key, cat), items)
    if key == "loco":
        left_items = []
        for pi in (3, 4, 5, 6, 7):
            mm = card_map.get(f"loco/loco_new__p{pi}.webp", {})
            zh = mm.get("zh", "翻越/跳跃")
            page_clips = mm.get("page_clips", [])
            left_items.append((
                "ours",
                f"pending/loco__loco_new__p{pi}_left.webp",
                f"../preview_orig/loco/loco_new__p{pi}_left.webp",
                f"{zh}（向左镜像）· loco_new · {pi}",
                f"p{pi} 整页水平镜像 · {anno_clips(page_clips)}",
            ))
        add_section("loco_left", CAT_TITLES["loco_left"], left_items)
        jump_items = []
        for clip, zh in JUMP_ZH:
            jump_items.append((
                "ours", f"jump/{clip}.webp", f"../preview_orig/jump/{clip}.webp",
                f"{zh} · 基础朝向（向右/上下）", f"clip {clip} · 原版向右基础朝向 · 逐帧根位移"))
            jump_items.append((
                "ours", f"jump/{clip}_left.webp", f"../preview_orig/jump/{clip}_left.webp",
                f"{zh} · 向左镜像", f"clip {clip} + FlipX · 围绕脚下原点水平镜像（向左）"))
        add_section("jump", CAT_TITLES["jump"], jump_items)
        ladder_items = []
        for clip, zh in LADDER_JUMP_ZH:
            ladder_items.append((
                "ours", f"jump/{clip}.webp", f"../preview_orig/jump/{clip}.webp",
                f"{zh} · 基础朝向", f"clip {clip} · 抓杆/背面爬梯 GIF · 原版逐帧根位移（extra4）"))
            ladder_items.append((
                "ours", f"jump/{clip}_left.webp", f"../preview_orig/jump/{clip}_left.webp",
                f"{zh} · 向左镜像", f"clip {clip} + FlipX · 围绕脚下原点水平镜像（向左）"))
        add_section("jump_ladder", CAT_TITLES["jump_ladder"], ladder_items)
        tube_items = []
        for clip, zh in TUBE_JUMP_ZH:
            tube_items.append((
                "ours", f"jump/{clip}.webp", f"../preview_orig/jump/{clip}.webp",
                f"{zh} · 基础朝向", f"clip {clip} · 侧面翻越.gif · 30帧逐帧根位移（extra4）"))
            tube_items.append((
                "ours", f"jump/{clip}_left.webp", f"../preview_orig/jump/{clip}_left.webp",
                f"{zh} · 向左镜像", f"clip {clip} + FlipX · 围绕脚下原点水平镜像（向左）"))
        add_section("jump_tube", CAT_TITLES["jump_tube"], tube_items)

head = """<!doctype html><html lang="zh"><head><meta charset="utf-8"><title>小鲸鱼换皮 · 当前动作对比预览</title>
<style>
body{margin:0;background:#1e2226;color:#dde3e8;font:14px/1.5 system-ui,"Microsoft YaHei",sans-serif}
header{position:sticky;top:0;z-index:9;background:#16191c;padding:8px 16px;border-bottom:1px solid #333;display:flex;gap:10px;flex-wrap:wrap;align-items:center}
header b{color:#7fd6ff}
nav a{color:#9fd0ff;text-decoration:none;margin-right:10px;font-size:13px;white-space:nowrap}
nav a:hover{text-decoration:underline}
nav{padding:6px 16px;background:#16191c;position:sticky;top:42px;z-index:8;border-bottom:1px solid #2a2e33;max-height:76px;overflow:auto}
label.v{font-size:13px;cursor:pointer;user-select:none}
h2{margin:24px 16px 8px;color:#8fd0ff;border-left:4px solid #3a8fd0;padding-left:8px}
h2 .cnt{font-size:13px;color:#8a97a1}
.grid{display:flex;flex-wrap:wrap;gap:10px;padding:0 16px}
.card{background:#282d33;border-radius:8px;padding:6px;width:436px}
.card.single{width:436px}
.pair{display:flex;gap:4px}
.pane{position:relative;flex:1;min-width:0}
.pane.single{width:100%}
.pane img{width:100%;height:300px;object-fit:contain;background:#6e787d;border-radius:4px;display:block}
.noimg{height:300px;border-radius:4px;background:#2f353b;border:1px dashed #55606a;display:flex;align-items:center;justify-content:center;text-align:center;color:#7f8b95;font-size:13px;line-height:1.6}
.tag{position:absolute;left:4px;top:4px;font-size:11px;padding:0 5px;border-radius:3px;color:#fff}
.mtag{background:#1c6fb0}.otag{background:#7a5a1a}
.t{font-size:12px;margin-top:4px;word-break:break-all}
.s{font-size:11px;color:#93a2ad}
body.only-m .pane.o{display:none} body.only-o .pane.m{display:none} body.only-o .card.single{display:none}
.note{padding:0 16px;color:#8a97a1;font-size:12px}
.sect-note{margin:4px 16px 8px;color:#a9bac7;font-size:12px;line-height:1.7;background:#232a30;border-left:3px solid #4a8ab5;padding:6px 10px;border-radius:3px}
</style></head><body>
<header><b>小鲸鱼换皮 · 当前动作对比预览</b><span id="stat"></span>
<label class="v"><input type="radio" name="v" value="both" checked>并排</label>
<label class="v"><input type="radio" name="v" value="only-m">只看鲸鱼皮肤</label>
<label class="v"><input type="radio" name="v" value="only-o">只看原版</label>
</header>
<nav>""" + "".join(nav) + """</nav>
<p class="note">左 = 鲸鱼皮肤（蓝标），右 = 原版复制人（黄标）。已接入的动作显示鲸鱼皮肤；未接入的动作左侧留空「待补」，右侧为原版参考；建造 / 收获区为单栏鲸鱼皮肤循环预览。未列出的其余游戏动作当前仍走原版。<br>clip 命名：pre = 起手/前摇，pst = 收尾/后摇，loop = 循环。</p>
"""
stat_text = f"已接入 {stat_real}/{stat_cards} 段，待补 {stat_cards - stat_real} 段（共 {len(nav)} 个动作组）"
script = f"""<script>
document.getElementById("stat").textContent="{stat_text}";
document.querySelectorAll('input[name=v]').forEach(r=>r.addEventListener('change',e=>{{document.body.classList.toggle('only-m',e.target.value==='only-m');document.body.classList.toggle('only-o',e.target.value==='only-o');}}));
</script></body></html>"""
open(OUT, "w", encoding="utf-8").write(head + "\n".join(cards) + script)
print("written", OUT, "groups", len(nav), "cards", stat_cards, "ours", stat_real)