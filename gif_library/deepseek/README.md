# 角色动作参考 GIF 素材库

用于给其它角色生成动作 GIF 时作为动作/姿态参考。共 47 个 GIF，中文命名，按类别分目录。

- 只收录当前在用的动作：待机、走路由 `work/preview_current/ours` 重新合成 GIF，其余为已定稿的 Gemini GIF。
- 已移除停用素材：拆分版爬梯上下、被埋钻地；未采用的斜向建造 GIF 不收录。
- 远程拾取/供应按五方向单独分类到 `08_远程拾取供应`；普通拾取/放置仍保留在 `05_工作与建造`。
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
| 02_攀爬与跳跃/爬梯.gif | 30 | 640x360 | loco_ladder / swim_climb 背面爬梯循环 |
| 02_攀爬与跳跃/抓杆过渡_站到抓.gif | 30 | 640x360 | floor_ladder / floor_pole 站立→抓杆 |
| 02_攀爬与跳跃/抓杆过渡_站到背爬.gif | 24 | 640x360 | ladder_climb 正面站立→背面爬梯 |
| 02_攀爬与跳跃/背面跳_抓梯.gif | 18 | 640x360 | ladder_ladder_1_0/2_0、ladder_pole 等梯子/杆之间背面跳跃 |
| 02_攀爬与跳跃/翻越.gif | 30 | 640x360 | loco_jump / swim_trans 翻越与入水出水过渡 |
| 02_攀爬与跳跃/下落落地.gif | 30 | 640x360 | fall_pre / fall_loop / fall_pst / fall_hard_pst |

### 04_管道与游泳

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 04_管道与游泳/进入运载管道.gif | 30 | 640x360 | tube_launcher / loco_tube / tube_jump 管道进入与漂浮 |
| 04_管道与游泳/踩水.gif | 30 | 640x360 | swim_tread 水中踩水/漂浮 |
| 04_管道与游泳/游泳.gif | 30 | 640x360 | swim_swim 水平游泳（头朝右，可旋转用于斜向/上下） |

### 05_工作与建造

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 05_工作与建造/原地建造.gif | 30 | 640x360 | build_in_place_pre/pst/loop |
| 05_工作与建造/建造_向前.gif | 30 | 640x360 | build_fwd 向前远程建造 |
| 05_工作与建造/建造_向上.gif | 30 | 640x360 | build_up 向上远程建造（斜上复用） |
| 05_工作与建造/建造_向下.gif | 30 | 640x360 | build_dn 向下远程建造（斜下复用） |
| 05_工作与建造/向前挖掘.gif | 30 | 640x360 | dig_fwd 及梯子变体 |
| 05_工作与建造/向上挖掘.gif | 30 | 640x360 | dig_up 及梯子变体 |
| 05_工作与建造/向下挖掘.gif | 30 | 640x360 | dig_dn 及梯子变体；镜像用于斜向下 |
| 05_工作与建造/斜向上挖掘.gif | 30 | 640x360 | dig_diag_up 及梯子变体 |
| 05_工作与建造/拾取东西.gif | 30 | 640x360 | pickup_pre/pst 普通拾取及梯子变体 |
| 05_工作与建造/放置东西.gif | 30 | 640x360 | place_pre/pst 普通放置及梯子变体 |
| 05_工作与建造/收获.gif | 30 | 640x360 | harvest 收获循环 |
| 05_工作与建造/操作机器.gif | 30 | 640x360 | back 背身侧面操作工业机器/面板；街机、地质调谐仪人物部分复用 |
| 05_工作与建造/穿装备.gif | 30 | 640x360 | equip / equip_clothing |

### 06_生活起居

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 06_生活起居/吃饭.gif | 30 | 640x360 | eat_floor / eat_table working_pre+pst（脱帽版复用） |
| 06_生活起居/坐着吃.gif | 30 | 640x360 | eat_loop / convo_loop 等吃饭循环 |
| 06_生活起居/上厕所.gif | 30 | 640x360 | toilet 正面坐姿，位置偏原点右侧 |
| 06_生活起居/憋尿.gif | 30 | 640x360 | bladder_idle 待机变体 |
| 06_生活起居/睡觉_侧躺被子.gif | 30 | 640x360 | sleep_bed working_loop；侧躺盖被嘴巴呼吸 |
| 06_生活起居/睡觉_仰躺.gif | 30 | 640x360 | dead_dupe / healing_bed；仰面平躺 |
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

### 08_远程拾取供应

| 文件 | 帧数 | 尺寸 | 对应动作/说明 |
|---|---:|---|---|
| 08_远程拾取供应/拾取_向前.gif | 30 | 640x360 | remote_pickup_fwd 远程拾取向前 |
| 08_远程拾取供应/拾取_斜上.gif | 30 | 640x360 | remote_pickup_diag_up 远程拾取斜上 |
| 08_远程拾取供应/拾取_向上.gif | 30 | 640x360 | remote_pickup_up 远程拾取向上 |
| 08_远程拾取供应/拾取_斜下.gif | 30 | 640x360 | remote_pickup_diag_dn 远程拾取斜下 |
| 08_远程拾取供应/拾取_向下.gif | 30 | 640x360 | remote_pickup_dn 远程拾取向下 |
| 08_远程拾取供应/供应_向前.gif | 30 | 640x360 | remote_store_fwd 远程供应向前 |
| 08_远程拾取供应/供应_斜上.gif | 30 | 640x360 | remote_store_diag_up 远程供应斜上 |
| 08_远程拾取供应/供应_向上.gif | 30 | 640x360 | remote_store_up 远程供应向上 |
| 08_远程拾取供应/供应_斜下.gif | 30 | 640x360 | remote_store_diag_dn 远程供应斜下 |
| 08_远程拾取供应/供应_向下.gif | 30 | 640x360 | remote_store_dn 远程供应向下 |
