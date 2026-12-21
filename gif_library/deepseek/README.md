# 角色动作参考 GIF 素材库

用于给其它角色生成动作 GIF 时作为动作/姿态参考。共 34 个 GIF，中文命名，按类别分目录。

- 早期已经拆成 PNG/kanim 的动画（待机、走路、爬梯、消防杆、被埋等）已由 `work/preview_current/ours` 重新合成 GIF。
- 已有 Gemini 提示词与补充提示词见 `提示词.md`。
- 原始来源：`work/gemini_gifs`、`work/preview_current/ours`、`work/kanim`。
- 可用 `tools/build_gif_library.py` 重新生成本目录。

## 目录


### 01_基础移动

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 01_基础移动/待机.gif | 30 | 640x360 | idle_default；早期 3.gif，由已拆分 PNG/kanim 重新合成 |
| 01_基础移动/走路.gif | 30 | 640x360 | floor_floor_1_0_loop；早期 4.gif，由已拆分 PNG/kanim 重新合成 |

### 02_攀爬与跳跃

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 02_攀爬与跳跃/爬梯_向上.gif | 30 | 640x360 | ladder_ladder_0_1_loop；早期 2.gif 上爬 |
| 02_攀爬与跳跃/爬梯_向下.gif | 30 | 640x360 | ladder_ladder_0_-1_loop；早期 2.gif 下爬反向 |
| 02_攀爬与跳跃/抓杆过渡_站到抓.gif | 30 | 640x360 | floor_ladder / floor_pole 站立→抓杆 |
| 02_攀爬与跳跃/抓杆过渡_站到背爬.gif | 24 | 640x360 | ladder_climb 正面站立→背面爬梯 |
| 02_攀爬与跳跃/背面跳_抓梯.gif | 18 | 640x360 | ladder_ladder_1_0/2_0、ladder_pole 等梯子/杆之间背面跳跃 |
| 02_攀爬与跳跃/翻越.gif | 30 | 640x360 | 旧版正面翻越；现用于游泳入水/出水翻上等位移动画 |
| 02_攀爬与跳跃/下落落地.gif | 30 | 640x360 | fall_pre / fall_loop / fall_pst / fall_hard_pst |
| 02_攀爬与跳跃/被埋钻地.gif | 30 | 640x360 | anim_bury_dupe_anim；早期 1.gif |

### 04_管道与游泳

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 04_管道与游泳/进入运载管道.gif | 30 | 640x360 | tube_launcher / loco_tube 管道进入与漂浮 |
| 04_管道与游泳/踩水.gif | 30 | 640x360 | swim_tread 水中踩水/漂浮 |
| 04_管道与游泳/游泳.gif | 30 | 640x360 | swim_swim 水平游泳（头朝右，可旋转用于斜向/上下） |

### 05_工作与建造

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 05_工作与建造/原地建造.gif | 30 | 640x360 | build_in_place_pre/pst/loop |
| 05_工作与建造/向前挖掘.gif | 30 | 640x360 | dig_fwd 及梯子变体 |
| 05_工作与建造/向上挖掘.gif | 30 | 640x360 | dig_up 及梯子变体 |
| 05_工作与建造/向下挖掘.gif | 30 | 640x360 | dig_dn 及梯子变体；镜像用于斜向下 |
| 05_工作与建造/斜向上挖掘.gif | 30 | 640x360 | dig_diag_up 及梯子变体 |
| 05_工作与建造/拾取东西.gif | 30 | 640x360 | pickup_pre/pst 及梯子变体 |
| 05_工作与建造/放置东西.gif | 30 | 640x360 | place_pre/pst 及梯子变体 |
| 05_工作与建造/操作机器.gif | 30 | 640x360 | 背身侧面操作工业机器/面板；街机、地质调谐仪人物部分复用 |
| 05_工作与建造/穿装备.gif | 30 | 640x360 | equip / equip_clothing |

### 06_生活起居

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 06_生活起居/吃饭.gif | 30 | 640x360 | eat_floor / eat_table working_pre+pst（脱帽版复用） |
| 06_生活起居/坐着吃.gif | 30 | 640x360 | eat_loop / convo_loop 等吃饭循环 |
| 06_生活起居/上厕所.gif | 30 | 640x360 | toilet 正面坐姿，位置偏原点右侧 |
| 06_生活起居/憋尿.gif | 30 | 640x360 | bladder_idle 待机变体 |
| 06_生活起居/睡觉_侧躺被子.gif | 30 | 640x360 | sleep_bed working_loop；侧躺盖被嘴巴呼吸 |
| 06_生活起居/上床.gif | 30 | 640x360 | sleep_bed_pre 站立→躺下过渡 |
| 06_生活起居/下床.gif | 30 | 640x360 | sleep_bed_pst 躺下→起身过渡 |
| 06_生活起居/伸懒腰.gif | 30 | 640x360 | morning_stretch 起床伸懒腰 |

### 07_情绪表达

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 07_情绪表达/开心.gif | 30 | 640x360 | happy1-8 / highfive / 跳舞复用 |
| 07_情绪表达/难过.gif | 30 | 640x360 | emote_depressed / fetal / unhappy / 饥饿待机复用 |
| 07_情绪表达/生气.gif | 30 | 640x360 | kick / break 踢打循环 |
| 07_情绪表达/发抖.gif | 30 | 640x360 | warm_default / 寒冷待机变体 |
