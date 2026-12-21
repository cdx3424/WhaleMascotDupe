import json, collections
p=r"D:\aiwork\queyang\AiMascotDupes\work\gemini_gifs\manifest.json"
man=json.load(open(p,encoding="utf-8"), object_pairs_hook=collections.OrderedDict)
# drop old if rerun
for k in ["loco_walk","loco_climb","loco_jump","loco_fall","loco_ladder","tube_launcher"]:
    man.pop(k,None)
man["loco_walk"] = collections.OrderedDict([
 ("zh","移动/走路"),
 ("src_anim","anim_loco_new_anim.bytes"),
 ("vanilla","anim_loco_new_kanim"),
 ("build",False),
 ("preview_pack","skin_whale_walk"),
 ("clips",["floor_floor_1_0_pre","floor_floor_1_0_loop","floor_floor_1_0_pst"]),
])
man["loco_climb"] = collections.OrderedDict([
 ("zh","爬梯"),
 ("src_anim","anim_loco_new_anim.bytes"),
 ("vanilla","anim_loco_new_kanim"),
 ("build",False),
 ("preview_pack","skin_whale_climb"),
 ("clips",["ladder_ladder_0_1_pre","ladder_ladder_0_1_loop","ladder_ladder_0_1_pst","ladder_ladder_0_-1_pre","ladder_ladder_0_-1_loop","ladder_ladder_0_-1_pst"]),
])
man["loco_jump"] = collections.OrderedDict([
 ("zh","翻越/跳跃"),
 ("gif","翻越.gif"),
 ("src_anim","anim_loco_new_anim.bytes"),
 ("vanilla","anim_loco_new_kanim"),
 ("pack","extra3"),
 ("fps",30.0),
 ("root_motion",True),
 ("match_orig_frames",True),
 ("clips",["floor_floor_2_0","floor_floor_2_-1","climb_down_2_-1","floor_floor_2_1","floor_floor_1_-2","floor_floor_1_-1","floor_floor_1_2","floor_floor_1_1","floor_floor_0_1","floor_floor_0_-1"]),
 ("prompt","再生成一个角色翻越障碍的 GIF：角色先站立准备，然后下蹲向前跃起，双手向前撑住并抬起双腿翻过障碍，最后落地站稳。不要出现任何障碍物、工具和场景道具，只要人物。人物在画面中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面"),
])
fall_hard = list(range(0,10))*6 + list(range(10,30)) + [29]*31
assert len(fall_hard)==111
man["loco_fall"] = collections.OrderedDict([
 ("zh","下落落地"),
 ("gif","下落落地.gif"),
 ("src_anim","anim_loco_new_anim.bytes"),
 ("vanilla","anim_loco_new_kanim"),
 ("pack","extra3"),
 ("fps",30.0),
 ("root_motion",True),
 ("match_orig_frames",True),
 ("clips",["fall_pre","fall_loop","fall_pst","fall_hard_pst"]),
 ("clip_ranges",collections.OrderedDict([("fall_pre",[0,6]),("fall_loop",[0,12]),("fall_pst",[8,30])])),
 ("clip_sequences",collections.OrderedDict([("fall_hard_pst",fall_hard)])),
 ("prompt","再生成一个角色从高处坠落并落地的 GIF：角色先在空中双臂上举、双腿弯曲挣扎下落，然后双脚落地深蹲缓冲，再慢慢站起来恢复站立。不要出现地面、工具和场景道具，只要人物。人物在画面中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面"),
])
man["loco_ladder"] = collections.OrderedDict([
 ("zh","梯子衔接"),
 ("gif","爬梯.gif"),
 ("src_anim","anim_loco_new_anim.bytes"),
 ("vanilla","anim_loco_new_kanim"),
 ("pack","extra3"),
 ("fps",30.0),
 ("root_motion",True),
 ("match_orig_frames",True),
 ("clips",["floor_ladder_0_0","ladder_floor_0_0","floor_ladder_0_1","ladder_floor_0_-1","floor_ladder_1_0","floor_ladder_0_-1","ladder_floor_0_1","floor_ladder_1_-1","ladder_floor_1_1","ladder_floor_1_0","floor_ladder_1_1","ladder_floor_1_-1","ladder_ladder_1_0","ladder_ladder_2_0","ladder_floor_2_1","ladder_floor_2_0","ladder_floor_2_-1","floor_ladder_2_1","floor_ladder_2_0","floor_ladder_2_-1"]),
 ("prompt","复用已有爬梯 GIF（2.gif），按原版 loco 各衔接 clip 的逐帧 snapto_pivot 根位移配合其原始帧数与 30fps 时长播放。"),
])
man["tube_launcher"] = collections.OrderedDict([
 ("zh","进入运载管道"),
 ("gif","进入运载管道.gif"),
 ("src_anim","anim_interacts_tube_launcher_anim.bytes"),
 ("vanilla","anim_interacts_tube_launcher_kanim"),
 ("pack","extra3"),
 ("fps",30.0),
 ("match_orig_frames",True),
 ("clips",["working_pre","working_loop","working_pst","wax"]),
 ("clip_ranges",collections.OrderedDict([("working_pre",[0,26]),("working_loop",[9,26]),("working_pst",[22,30]),("wax",[0,26])])),
 ("prompt","再生成一个角色进入运载管道的 GIF：角色先站着左右张望并转身背对画面，然后双脚离地、双臂张开漂浮在管道中随气流轻轻晃动，最后恢复站立。不要出现任何管道、按钮、工具和场景道具，只要人物。人物在画面中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面"),
])
json.dump(man,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("manifest kinds",len(man),list(man.keys()))
