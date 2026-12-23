using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using HarmonyLib;
using KMod;
using UnityEngine;
using UnityEngine.UI;

namespace WhaleMascotDupe
{
    public static class WhaleSkins
    {
        public sealed class Skin
        {
            public string id;
            public string label;
            public KAnimFile bury;
            public KAnimFile climb;
            public KAnimFile idle;
            public KAnimFile walk;
            public KAnimFile pole;
            public Dictionary<string, KAnimFile> extras = new Dictionary<string, KAnimFile>();
        }

        public static readonly List<Skin> All = new List<Skin>();
        // kind -> 原版 anim 文件名（如 build_in_place -> anim_construction_default_kanim；多个用逗号分隔）
        public static readonly Dictionary<string, string> KindVanilla = new Dictionary<string, string>();
        public static bool Ready;
        static readonly Dictionary<string, string> assigned = new Dictionary<string, string>();
        static readonly Dictionary<string, string> labels = new Dictionary<string, string>();
        static string modDir;
        static bool inited;

        public static void Init()
        {
            if (inited) return;
            inited = true;
            try
            {
                modDir = Path.GetDirectoryName(typeof(WhaleSkins).Assembly.Location);
                LoadConfig();

                var mods = typeof(Assets).GetField("ModLoadedKAnims", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public).GetValue(null) as IList<KAnimFile>;
                var byId = new Dictionary<string, Skin>();
                if (mods != null)
                {
                    for (int i = 0; i < mods.Count; i++)
                    {
                        KAnimFile f = mods[i];
                        if (f == null) continue;
                        string n = f.name;
                        if (!n.StartsWith("skin_", StringComparison.OrdinalIgnoreCase)) continue;
                        string core = n.EndsWith("_kanim", StringComparison.OrdinalIgnoreCase) ? n.Substring(0, n.Length - 6) : n;
                        string id = null;
                        string kind = null;
                        foreach (var kv in labels)
                        {
                            if (kv.Key == "vanilla") continue;
                            string pfx = "skin_" + kv.Key + "_";
                            if (core.StartsWith(pfx, StringComparison.OrdinalIgnoreCase))
                            {
                                id = kv.Key;
                                kind = core.Substring(pfx.Length);
                                break;
                            }
                        }
                        if (string.IsNullOrEmpty(id) || string.IsNullOrEmpty(kind)) continue;
                        bool isBury = kind == "bury";
                        bool isClimb = kind == "climb";
                        bool isIdle = kind == "idle";
                        bool isWalk = kind == "walk";
                        bool isPole = kind == "pole";
                        bool isBase = kind == "base";
                        Skin s;
                        if (!byId.TryGetValue(id, out s)) { s = new Skin { id = id }; byId[id] = s; }
                        if (isBase)
                        {
                            // 合并基础包：1 个 KAnimFile 同时承载 bury/climb/idle/walk/pole，减少占用 atlas
                            s.bury = f; s.climb = f; s.idle = f; s.walk = f; s.pole = f;
                        }
                        else if (isBury) s.bury = f;
                        else if (isClimb) s.climb = f;
                        else if (isIdle) s.idle = f;
                        else if (isWalk) s.walk = f;
                        else if (isPole) s.pole = f;
                        else s.extras[kind] = f;
                        Debug.Log("[WHALE] found skin anim '" + n + "' id=" + id + " kind=" + kind);
                    }
                }
                foreach (var kv in byId)
                {
                    Skin s = kv.Value;
                    if (s.bury == null || s.climb == null) continue;
                    string lab;
                    s.label = labels.TryGetValue(s.id, out lab) ? lab : s.id;
                    All.Add(s);
                }
                All.Insert(0, new Skin { id = "vanilla", label = labels.ContainsKey("vanilla") ? labels["vanilla"] : "原皮" });
                LoadAssignments();
                Ready = true;
                Debug.Log("[WHALE] skins ready: " + All.Count + " (custom " + (All.Count - 1) + ")");
            }
            catch (Exception e) { Debug.LogError("[WHALE] skins init failed: " + e); }
        }

        static void LoadConfig()
        {
            labels["vanilla"] = "原皮";
            try
            {
                string p = Path.Combine(modDir, "skins.txt");
                if (File.Exists(p))
                {
                    foreach (string raw in File.ReadAllLines(p))
                    {
                        string ln = raw.Trim();
                        if (ln.Length == 0 || ln.StartsWith("#")) continue;
                        int eq = ln.IndexOf('=');
                        if (eq <= 0) continue;
                        labels[ln.Substring(0, eq).Trim()] = ln.Substring(eq + 1).Trim();
                    }
                }
                // 额外动作 kind -> 原版 anim 文件名映射
                string mp = Path.Combine(modDir, "skin_anim_map.txt");
                if (File.Exists(mp))
                {
                    foreach (string raw in File.ReadAllLines(mp))
                    {
                        string ln = raw.Trim();
                        if (ln.Length == 0 || ln.StartsWith("#")) continue;
                        int eq = ln.IndexOf('=');
                        if (eq <= 0) continue;
                        AddVanillaMap(ln.Substring(0, eq).Trim(), ln.Substring(eq + 1).Trim());
                    }
                }
                if (!KindVanilla.ContainsKey("bury")) KindVanilla["bury"] = "anim_bury_dupe_kanim";
                if (!KindVanilla.ContainsKey("climb")) KindVanilla["climb"] = "anim_climb_slow_kanim";
                if (!KindVanilla.ContainsKey("idle")) KindVanilla["idle"] = "anim_idles_default_kanim";
                if (!KindVanilla.ContainsKey("walk")) KindVanilla["walk"] = "anim_loco_new_kanim";
                if (!KindVanilla.ContainsKey("pole")) KindVanilla["pole"] = "anim_loco_firepole_kanim";
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] read skins.txt failed: " + e.Message); }
        }

        static void AddVanillaMap(string kind, string val)
        {
            string old;
            if (!KindVanilla.TryGetValue(kind, out old) || string.IsNullOrEmpty(old))
            {
                KindVanilla[kind] = val;
                return;
            }
            var parts = new List<string>();
            foreach (string p in (old + "," + val).Split(','))
            {
                string s = p.Trim();
                if (s.Length == 0) continue;
                bool dup = false;
                for (int i = 0; i < parts.Count; i++) if (string.Equals(parts[i], s, StringComparison.OrdinalIgnoreCase)) { dup = true; break; }
                if (!dup) parts.Add(s);
            }
            KindVanilla[kind] = string.Join(",", parts.ToArray());
        }

        public static List<string> GetVanillaNames(string kind)
        {
            var res = new List<string>();
            string s;
            if (string.IsNullOrEmpty(kind) || !KindVanilla.TryGetValue(kind, out s) || string.IsNullOrEmpty(s)) return res;
            foreach (string p in s.Split(','))
            {
                string v = p.Trim();
                if (v.Length > 0) res.Add(v);
            }
            return res;
        }

        public static bool VanillaMatches(string kind, string vanillaName)
        {
            if (string.IsNullOrEmpty(kind) || string.IsNullOrEmpty(vanillaName)) return false;
            List<string> names = GetVanillaNames(kind);
            for (int i = 0; i < names.Count; i++)
                if (string.Equals(names[i], vanillaName, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        static void LoadAssignments()
        {
            try
            {
                string p = Path.Combine(modDir, "skin_assignments.txt");
                if (!File.Exists(p)) return;
                foreach (string raw in File.ReadAllLines(p))
                {
                    int tab = raw.IndexOf('\t');
                    if (tab <= 0) continue;
                    assigned[raw.Substring(0, tab)] = raw.Substring(tab + 1).Trim();
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] read assignments failed: " + e.Message); }
        }

        static void SaveAssignments()
        {
            try
            {
                string p = Path.Combine(modDir, "skin_assignments.txt");
                var lines = new List<string>();
                foreach (var kv in assigned) lines.Add(kv.Key + "\t" + kv.Value);
                File.WriteAllLines(p, lines.ToArray());
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] save assignments failed: " + e.Message); }
        }

        public static string DupeKey(MinionIdentity id)
        {
            if (id == null) return null;
            string n = id.GetProperName();
            return string.IsNullOrEmpty(n) ? ("dupe_" + id.GetInstanceID()) : n;
        }

        public static Skin Find(string id)
        {
            for (int i = 0; i < All.Count; i++) if (All[i].id == id) return All[i];
            return All.Count > 0 ? All[0] : null;
        }

        public static string GetAssignedId(MinionIdentity id)
        {
            string key = DupeKey(id);
            string sid;
            if (key != null && assigned.TryGetValue(key, out sid) && Find(sid) != null && sid != "vanilla") return sid;
            return "vanilla";
        }

        public static Skin GetAssigned(MinionIdentity id)
        {
            return Find(GetAssignedId(id));
        }

        public static MinionIdentity OwnerOf(KAnimControllerBase c)
        {
            if (c == null) return null;
            MinionIdentity id = c.GetComponent<MinionIdentity>();
            if (id == null) id = c.GetComponentInParent<MinionIdentity>();
            if (id == null) id = c.GetComponentInChildren<MinionIdentity>();
            return id;
        }

        static readonly BindingFlags F = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
        public static bool HasOverride(KAnimControllerBase c, KAnimFile f)
        {
            if (c == null || f == null) return false;
            IList ov = typeof(KAnimControllerBase).GetField("overrideAnimFiles", F).GetValue(c) as IList;
            if (ov == null) return false;
            for (int i = 0; i < ov.Count; i++)
            {
                object o = ov[i]; if (o == null) continue;
                FieldInfo ff = o.GetType().GetField("file", F);
                if (ff != null)
                {
                    KAnimFile kf = ff.GetValue(o) as KAnimFile;
                    if (kf == f) return true;
                }
            }
            return false;
        }

        public static bool IsBuryActive(KAnimControllerBase c)
        {
            if (c == null) return false;
            IList ov = typeof(KAnimControllerBase).GetField("overrideAnimFiles", F).GetValue(c) as IList;
            if (ov == null) return false;
            for (int i = 0; i < ov.Count; i++)
            {
                object o = ov[i]; if (o == null) continue;
                FieldInfo ff = o.GetType().GetField("file", F);
                if (ff == null) continue;
                KAnimFile kf = ff.GetValue(o) as KAnimFile;
                if (kf != null && kf.name == "anim_bury_dupe_kanim") return true;
            }
            return false;
        }

        public static void Apply(MinionIdentity id, string skinId)
        {
            if (id == null) return;
            string key = DupeKey(id);
            Skin old = GetAssigned(id);
            Skin nu = Find(skinId);
            if (nu == null) nu = Find("vanilla");
            KAnimControllerBase[] ctrls = id.GetComponentsInChildren<KAnimControllerBase>(true);
            for (int i = 0; i < ctrls.Length; i++)
            {
                KAnimControllerBase c = ctrls[i];
                if (c == null) continue;
                JumpRootDriver.Clear(c);
                if (old != null)
                {
                    if (old.climb != null && HasOverride(c, old.climb)) c.RemoveAnimOverrides(old.climb);
                    if (old.bury != null && HasOverride(c, old.bury)) c.RemoveAnimOverrides(old.bury);
                    if (old.idle != null && HasOverride(c, old.idle)) c.RemoveAnimOverrides(old.idle);
                    if (old.walk != null && HasOverride(c, old.walk)) c.RemoveAnimOverrides(old.walk);
                    if (old.pole != null && HasOverride(c, old.pole)) c.RemoveAnimOverrides(old.pole);
                    if (old.extras != null)
                    {
                        foreach (var kv in old.extras)
                        {
                            if (kv.Value != null && HasOverride(c, kv.Value)) c.RemoveAnimOverrides(kv.Value);
                        }
                    }
                }
            }
            KAnimControllerBase root = id.GetComponent<KAnimControllerBase>();
            if (root != null)
            {
                if (nu.idle != null && !HasOverride(root, nu.idle)) root.AddAnimOverrides(nu.idle, 1000f);
                if (nu.walk != null && !HasOverride(root, nu.walk)) root.AddAnimOverrides(nu.walk, 1000f);
                if (nu.pole != null && !HasOverride(root, nu.pole)) root.AddAnimOverrides(nu.pole, 1000f);
                if (nu.bury != null && IsBuryActive(root) && !HasOverride(root, nu.bury)) root.AddAnimOverrides(nu.bury, 10f);
            }
            if (root != null && nu != null && nu.extras != null && nu.extras.Count > 0)
            {
                // 额外包（extra1/extra3）是常驻覆写包：不依赖当前是否恰好有匹配的原版动画文件在播，
                // 直接全部挂到主控制器上，避免读档/切换动作后偶发丢包导致部分动作退回原版。
                EnsureExtrasResident(root, nu);
            }
            assigned[key] = nu.id;
            SaveAssignments();
            Debug.Log("[WHALE] skin '" + nu.id + "' applied to " + key);
        }

        static bool HasSourceAnim(KAnimControllerBase c, string vanillaName)
        {
            if (c == null || vanillaName == null || c.AnimFiles == null) return false;
            for (int i = 0; i < c.AnimFiles.Length; i++)
            {
                KAnimFile f = c.AnimFiles[i];
                if (f != null && f.name == vanillaName) return true;
            }
            return false;
        }

        static List<string> GetOverrideNames(KAnimControllerBase c)
        {
            var names = new List<string>();
            if (c == null) return names;
            IList ov = typeof(KAnimControllerBase).GetField("overrideAnimFiles", F).GetValue(c) as IList;
            if (ov == null) return names;
            for (int i = 0; i < ov.Count; i++)
            {
                object o = ov[i]; if (o == null) continue;
                FieldInfo ff = o.GetType().GetField("file", F);
                if (ff == null) continue;
                KAnimFile kf = ff.GetValue(o) as KAnimFile;
                if (kf != null && !kf.name.StartsWith("skin_", StringComparison.OrdinalIgnoreCase)) names.Add(kf.name);
            }
            return names;
        }

        public static void AddExtrasForVanilla(KAnimControllerBase c, Skin s, string vanillaName)
        {
            if (c == null || s == null || s.extras == null || string.IsNullOrEmpty(vanillaName)) return;
            if (vanillaName.StartsWith("skin_", StringComparison.OrdinalIgnoreCase)) return;
            List<KAnimFile> add = null;
            foreach (var kv in s.extras)
            {
                if (!VanillaMatches(kv.Key, vanillaName)) continue;
                if (kv.Value != null && !HasOverride(c, kv.Value))
                {
                    if (add == null) add = new List<KAnimFile>();
                    add.Add(kv.Value);
                }
            }
            if (add == null) return;
            for (int i = 0; i < add.Count; i++)
            {
                c.AddAnimOverrides(add[i], 50f);
                Debug.Log("[WHALE] extra override added " + add[i].name + " for " + vanillaName + " on " + c.gameObject.name);
            }
        }

        public static void RemoveExtrasForVanilla(KAnimControllerBase c, Skin s, string vanillaName)
        {
            if (c == null || s == null || s.extras == null || string.IsNullOrEmpty(vanillaName)) return;
            List<KAnimFile> rem = null;
            foreach (var kv in s.extras)
            {
                if (kv.Key == "extra1" || kv.Key == "extra3" || kv.Key == "extra4" || kv.Key == "extra5" || kv.Key == "extra6") continue; // 常驻包：含通用交互/移动/床铺/跳跃/多方向建造/远程拾取供应等，随皮肤常驻，不随单个工作动画结束而卸载
                if (!VanillaMatches(kv.Key, vanillaName)) continue;
                if (kv.Value != null && HasOverride(c, kv.Value))
                {
                    if (rem == null) rem = new List<KAnimFile>();
                    rem.Add(kv.Value);
                }
            }
            if (rem == null) return;
            for (int i = 0; i < rem.Count; i++)
            {
                c.RemoveAnimOverrides(rem[i]);
                Debug.Log("[WHALE] extra override removed " + rem[i].name + " for " + vanillaName);
            }
        }

        public static void AddExtrasForActive(KAnimControllerBase c, MinionIdentity id, Skin s)
        {
            if (c == null || s == null || s.extras == null || s.extras.Count == 0) return;
            try
            {
                if (c.AnimFiles != null)
                {
                    for (int i = 0; i < c.AnimFiles.Length; i++)
                    {
                        KAnimFile f = c.AnimFiles[i];
                        if (f != null) AddExtrasForVanilla(c, s, f.name);
                    }
                }
                var names = GetOverrideNames(c);
                for (int i = 0; i < names.Count; i++) AddExtrasForVanilla(c, s, names[i]);
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] add extras active err " + e.Message); }
        }

        // 常驻额外包兜底：缺哪个补哪个（优先级 50，低于自身 idle/walk/pole 的 1000，不影响皮肤替换）
        public static void EnsureExtrasResident(KAnimControllerBase c, Skin s)
        {
            if (c == null || s == null || s.extras == null || s.extras.Count == 0) return;
            try
            {
                foreach (var kv in s.extras)
                {
                    if (kv.Value != null && !HasOverride(c, kv.Value))
                    {
                        c.AddAnimOverrides(kv.Value, 50f);
                        Debug.Log("[WHALE] resident extra added " + kv.Value.name + " on " + c.gameObject.name);
                    }
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] ensure extras err " + e.Message); }
        }

        static readonly ConditionalWeakTable<KAnimControllerBase, object> equipActive = new ConditionalWeakTable<KAnimControllerBase, object>();

        public static void SetEquipActive(KAnimControllerBase c, bool on)
        {
            if (c == null) return;
            if (on) { equipActive.Remove(c); equipActive.Add(c, true); }
            else equipActive.Remove(c);
        }

        public static bool IsEquipActive(KAnimControllerBase c)
        {
            object o;
            return c != null && equipActive.TryGetValue(c, out o);
        }

        static bool IsEatFile(string n)
        {
            return n == "anim_eat_floor_kanim" || n == "anim_eat_table_kanim" || n == "anim_eat_table_l_kanim" || n == "anim_eat_table_r_kanim";
        }

        static bool IsToiletFile(string n)
        {
            return n == "anim_interacts_outhouse_kanim" || n == "anim_interacts_toiletflush_kanim" || n == "anim_interacts_toilet_wall_kanim" || n == "anim_interacts_gravitas_toilet_kanim";
        }

        // 按当前控制器上激活的原版交互动画文件，判断 working_pre/loop/pst 应该用哪套鲸鱼动作：
        // eat=吃饭；toilet=上厕所；tube=进入运载管道；其余 anim_interacts_*/anim_use_machine=背身侧面操作机器；equip=穿装备。
        public static string GetInteractCategory(KAnimControllerBase c)
        {
            if (c == null) return null;
            if (IsEquipActive(c)) return "equip";
            List<string> names = GetOverrideNames(c);
            bool machine = false;
            for (int i = 0; i < names.Count; i++)
            {
                string n = names[i];
                if (IsEatFile(n)) return "eat";
                if (IsToiletFile(n)) return "toilet";
                if (n == "anim_interacts_tube_launcher_kanim") return "tube";
                if (n == "anim_sleep_bed_kanim" || n == "anim_rest_bed_kanim") return "sleep";
                if (n == "anim_healing_bed_kanim") return "heal";
                if (n == "anim_interacts_geotuner_kanim") return "geotuner";
                if (n.IndexOf("arcade_cabinet_playertwo", StringComparison.OrdinalIgnoreCase) >= 0) return "arcade_r";
                if (n.StartsWith("anim_interacts_arcade_cabinet_playerone", StringComparison.OrdinalIgnoreCase)) return "arcade";
                if (n.StartsWith("anim_interacts_phonobox_dance", StringComparison.OrdinalIgnoreCase) ||
                    n.StartsWith("anim_interacts_robotdance", StringComparison.OrdinalIgnoreCase)) return "dance";
                if (n == "anim_use_machine_kanim" || n.StartsWith("anim_interacts_", StringComparison.OrdinalIgnoreCase)) machine = true;
            }
            return machine ? "machine" : null;
        }

        // 特殊待机状态（憋尿/寒冷/开心/饥饿）激活时，把 idle_pre/default/pst 重定向到各自专属的鲸鱼 clip。
        public static string GetIdleVariant(KAnimControllerBase c)
        {
            if (c == null) return null;
            List<string> names = GetOverrideNames(c);
            for (int i = 0; i < names.Count; i++)
            {
                string n = names[i];
                if (n == "anim_idle_bladder_kanim") return "bladder";
                if (n == "anim_idle_cold_kanim") return "cold";
                if (n == "anim_idle_happy_kanim") return "happy";
                if (n == "anim_idle_food_kanim") return "food";
            }
            return null;
        }

        // 路过打招呼（DupeGreetingManager 随机播 Wave / Wave_Shy / FingerGuns，游泳时 Wave_Swim）
        // 激活对应的原版 react 文件时，把 react 指到皮肤自己的挥手 clip；没有该 clip 的皮肤仍回退原版。
        public static string GetGreetingClip(KAnimControllerBase c)
        {
            List<string> names = GetOverrideNames(c);
            for (int i = 0; i < names.Count; i++)
            {
                string n = names[i];
                if (n == "anim_react_wave_kanim") return "whale_wave_react";
                if (n == "anim_react_wave_shy_kanim") return "whale_wave_shy_react";
                if (n == "anim_react_wave_swim_kanim") return "whale_wave_swim_react";
                if (n == "anim_react_fingerguns_kanim") return "whale_fingerguns_react";
            }
            return null;
        }

        // 路过“赞赏/鼓励”别人（WorkPasserbyAcknowledgement -> Emotes.ThumbsUp）：
        // 原版播放 anim_react_thumbsup(_swim)_kanim 的 react clip，皮肤包里没有 react 会直接变回原版小人。
        public static string GetAppreciationClip(KAnimControllerBase c)
        {
            List<string> names = GetOverrideNames(c);
            for (int i = 0; i < names.Count; i++)
            {
                string n = names[i];
                if (n == "anim_react_thumbsup_kanim") return "whale_thumbsup_react";
                if (n == "anim_react_thumbsup_swim_kanim") return "whale_thumbsup_swim_react";
            }
            return null;
        }

        // 其它还没做专属素材的 react 类表情（唱歌/研究完成/震惊等）：只要当前激活的是 anim_react_* 原版文件，
        // 就把 react 兜底到皮肤包的 idle_emote，避免任何表情播放时退回原版皮肤。
        public static bool IsAnyReactionActive(KAnimControllerBase c)
        {
            List<string> names = GetOverrideNames(c);
            for (int i = 0; i < names.Count; i++)
            {
                if (names[i] != null && names[i].StartsWith("anim_react_", StringComparison.OrdinalIgnoreCase)) return true;
            }
            return false;
        }

        // 起床伸懒腰表情：anim_react_morning_stretch_kanim 激活时把 react 指到鲸鱼伸懒腰 clip。
        public static bool IsMorningStretchActive(KAnimControllerBase c)
        {
            List<string> names = GetOverrideNames(c);
            for (int i = 0; i < names.Count; i++)
                if (names[i] == "anim_react_morning_stretch_kanim") return true;
            return false;
        }

        // 装备动作：不让原版 anim_equip_clothing_kanim 进入控制器（它的贴图会额外占 1 个 atlas），
        // 直接用鲸鱼 extra2 替代其角色，避免 Human 批次超过 11 个可用 atlas 槽位。
        public static KAnimFile GetEquipOverride(KAnimControllerBase c, KAnimFile vanilla)
        {
            if (c == null || vanilla == null || vanilla.name != "anim_equip_clothing_kanim") return null;
            MinionIdentity id = OwnerOf(c);
            if (id == null) return null;
            Skin s = GetAssigned(id);
            if (s == null) return null;
            if (s.extras != null)
            {
                foreach (var kv in s.extras)
                {
                    if (kv.Value != null && VanillaMatches(kv.Key, vanilla.name)) return kv.Value;
                }
            }
            // 单图集合包：穿装备动画已合并进 base 时，同样跳过原版 equip 文件（省 1 个 atlas 槽位）；
            // 没有该动画的皮肤（如尚未生成 equip 的 Claude）继续走原版动画。
            KAnimFile merged = s.idle ?? s.climb ?? s.bury;
            if (merged != null)
            {
                try
                {
                    KAnimFileData d = merged.GetData();
                    for (int i = 0; i < d.animCount; i++)
                    {
                        if (d.GetAnim(i).name == "whale_equip_working_pre") return merged;
                    }
                }
                catch { }
            }
            return null;
        }
    }

    public sealed class ModInfo : UserMod2
    {
        public override void OnLoad(Harmony harmony)
        {
            base.OnLoad(harmony);
            harmony.PatchAll();

            Debug.Log("[WHALE] OnLoad: per-dupe skin patches installed");
        }
    }

    [HarmonyPatch(typeof(KAnimGroupFile), "LoadAll")]
    internal static class LoadAllPatch
    {
        static void Prefix()
        {
            WhaleSkins.Init();
            try
            {
                var mods = typeof(Assets).GetField("ModLoadedKAnims", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public).GetValue(null) as IList<KAnimFile>;
                if (mods != null)
                {
                    for (int i = 0; i < mods.Count; i++)
                    {
                        KAnimFile f = mods[i];
                        if (f != null && f.name.StartsWith("skin_", StringComparison.OrdinalIgnoreCase))
                            Debug.Log("[WHALE] mod anim ready: " + f.name);
                    }
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] list mod anims failed: " + e.Message); }
            try { HookSkinsIntoBatchGroups(); }
            catch (Exception e) { Debug.LogWarning("[WHALE] hook batch group failed: " + e + "\n" + e.StackTrace); }
        }

        static void Postfix()
        {
            try
            {
                for (int i = 0; i < WhaleSkins.All.Count; i++)
                {
                    WhaleSkins.Skin sk = WhaleSkins.All[i];
                    if (sk == null || sk.id == "vanilla") continue;
                    LogLoaded(sk.bury);
                    LogLoaded(sk.climb);
                    LogLoaded(sk.idle);
                    LogLoaded(sk.walk);
                    LogLoaded(sk.pole);
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] postload log err " + e.Message); }
        }

        static void LogLoaded(KAnimFile f)
        {
            if (f == null) return;
            try
            {
                KAnimFileData d = f.GetData();
                string s = "[WHALE] post " + f.name + " batch=" + d.batchTag + " buildIdx=" + d.buildIndex + " anims=" + d.animCount + " fileBatch=" + f.batchTag;
                if (d.animCount > 0)
                {
                    KAnim.Anim a = d.GetAnim(0);
                    s += " clip0=" + a.name + " frames=" + a.numFrames + " fps=" + a.frameRate;
                }
                if (d.build != null && d.build.symbols != null && d.build.symbols.Length > 0)
                    s += " sym0=" + d.build.symbols[0].hash + " symFrames=" + d.build.symbols[0].numFrames;
                Debug.Log(s);
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] logloaded err " + f.name + ": " + e.Message); }
        }

        // 自定义 mod KAnimFile 默认不在任何批次分组里；借原版同类动画的 homedirectory/group，把build贴图与符号真正注册进渲染批次
        static void HookSkinsIntoBatchGroups()
        {
            Type kgType = typeof(KAnimFile).Assembly.GetType("KAnimGroupFile");
            if (kgType == null) kgType = typeof(Assets).Assembly.GetType("KAnimGroupFile");
            if (kgType == null) { Debug.LogWarning("[WHALE] KAnimGroupFile type not found"); return; }
            FieldInfo gfField = kgType.GetField("groupfile", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
            object gf = gfField != null ? gfField.GetValue(null) : null;
            if (gf == null) { Debug.LogWarning("[WHALE] groupfile null"); return; }
            IList groups = kgType.GetField("groups", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(gf) as IList;
            IList currentGroup = kgType.GetField("currentGroup", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(gf) as IList;
            if (groups == null) return;
            Type groupType = null;
            foreach (object g in groups) { if (g != null) { groupType = g.GetType(); break; } }
            if (groupType == null) return;
            FieldInfo fAnimNames = groupType.GetField("animNames", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            FieldInfo fAnimFiles = groupType.GetField("animFiles", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            FieldInfo fId = groupType.GetField("id", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            FieldInfo fHome = typeof(KAnimFile).GetField("homedirectory", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            FieldInfo fBatch = typeof(KAnimFile).GetField("_batchTag", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);

            List<KAnimFile> allAnims = typeof(Assets).GetField("Anims", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic).GetValue(null) as List<KAnimFile>;
            if (allAnims == null)
            {
                var mods = typeof(Assets).GetField("ModLoadedKAnims", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic).GetValue(null) as List<KAnimFile>;
                allAnims = mods;
            }
            if (allAnims == null) return;

            foreach (WhaleSkins.Skin sk in WhaleSkins.All)
            {
                if (sk == null || sk.id == "vanilla") continue;
                HookOne(sk.bury, "anim_bury_dupe_kanim", allAnims, groups, groupType, fAnimNames, fAnimFiles, fId, fHome, fBatch, currentGroup);
                HookOne(sk.climb, "anim_climb_slow_kanim", allAnims, groups, groupType, fAnimNames, fAnimFiles, fId, fHome, fBatch, currentGroup);
                HookOne(sk.idle, "anim_idles_default_kanim", allAnims, groups, groupType, fAnimNames, fAnimFiles, fId, fHome, fBatch, currentGroup);
                HookOne(sk.walk, "anim_loco_new_kanim", allAnims, groups, groupType, fAnimNames, fAnimFiles, fId, fHome, fBatch, currentGroup);
                HookOne(sk.pole, "anim_loco_firepole_kanim", allAnims, groups, groupType, fAnimNames, fAnimFiles, fId, fHome, fBatch, currentGroup);
                if (sk.extras != null)
                {
                    foreach (var kv in sk.extras)
                    {
                        if (kv.Value == null) continue;
                        List<string> vans = WhaleSkins.GetVanillaNames(kv.Key);
                        for (int vi = 0; vi < vans.Count; vi++)
                            HookOne(kv.Value, vans[vi], allAnims, groups, groupType, fAnimNames, fAnimFiles, fId, fHome, fBatch, currentGroup);
                    }
                }
            }
        }

        static void HookOne(KAnimFile modFile, string vanillaName, List<KAnimFile> allAnims, IList groups, Type groupType,
            FieldInfo fAnimNames, FieldInfo fAnimFiles, FieldInfo fId, FieldInfo fHome, FieldInfo fBatch, IList currentGroup)
        {
            if (modFile == null) return;
            KAnimFile vanilla = null;
            for (int i = 0; i < allAnims.Count; i++)
            {
                KAnimFile f = allAnims[i];
                if (f != null && f != modFile && f.name == vanillaName) { vanilla = f; break; }
            }
            if (vanilla == null) { Debug.LogWarning("[WHALE] vanilla anim not found: " + vanillaName); return; }
            string home = fHome != null ? fHome.GetValue(vanilla) as string : null;
            object target = null;
            foreach (object g in groups)
            {
                if (g == null) continue;
                IList af = fAnimFiles.GetValue(g) as IList;
                if (af != null)
                {
                    for (int i = 0; i < af.Count; i++) { if (ReferenceEquals(af[i], vanilla)) { target = g; break; } }
                }
                if (target != null) break;
            }
            if (target == null)
            {
                foreach (object g in groups)
                {
                    if (g == null) continue;
                    IList an = fAnimNames.GetValue(g) as IList;
                    if (an == null) continue;
                    for (int i = 0; i < an.Count; i++)
                    {
                        HashedString h = (HashedString)an[i];
                        if (h == (HashedString)vanillaName) { target = g; break; }
                    }
                    if (target != null) break;
                }
            }
            if (target == null) { Debug.LogWarning("[WHALE] batch group not found for " + vanillaName); return; }
            HashedString gid = (HashedString)fId.GetValue(target);
            IList files = fAnimFiles.GetValue(target) as IList;
            bool alreadyInTarget = false;
            if (files != null)
            {
                for (int i = 0; i < files.Count; i++) { if (ReferenceEquals(files[i], modFile)) { alreadyInTarget = true; break; } }
            }
            if (!alreadyInTarget)
            {
                if (fHome != null && home != null) fHome.SetValue(modFile, home);
                if (fBatch != null) fBatch.SetValue(modFile, gid);
                // 先从原来的 mod 分组移除，避免同一个 KAnimFile 被两个分组重复解析动画，导致动画批次错乱/抽搐
                foreach (object g in groups)
                {
                    if (g == null || ReferenceEquals(g, target)) continue;
                    IList gf = fAnimFiles.GetValue(g) as IList;
                    if (gf != null)
                    {
                        for (int i = gf.Count - 1; i >= 0; i--) if (ReferenceEquals(gf[i], modFile)) gf.RemoveAt(i);
                    }
                    IList gn = fAnimNames.GetValue(g) as IList;
                    if (gn != null)
                    {
                        HashedString mh0 = (HashedString)modFile.name;
                        for (int i = gn.Count - 1; i >= 0; i--) if (((HashedString)gn[i]) == mh0) gn.RemoveAt(i);
                    }
                }
                if (files != null) files.Add(modFile);
                IList names = fAnimNames.GetValue(target) as IList;
                if (names != null)
                {
                    HashedString mh = (HashedString)modFile.name;
                    bool has = false;
                    for (int i = 0; i < names.Count; i++) if (((HashedString)names[i]) == mh) { has = true; break; }
                    if (!has) names.Add(mh);
                }
            }
            else if (fBatch != null)
            {
                // 同一个包映射到多个原版动画时，保持首次挂接的 home，只补当前原版动画的 home -> group 映射
                fBatch.SetValue(modFile, gid);
            }
            if (currentGroup != null && home != null)
            {
                bool hasPair = false;
                for (int i = 0; i < currentGroup.Count; i++)
                {
                    object pair = currentGroup[i];
                    Type pt = pair.GetType();
                    FieldInfo ff = pt.GetField("first");
                    if (ff != null && ((HashedString)ff.GetValue(pair)) == (HashedString)home) { hasPair = true; break; }
                }
                if (!hasPair && currentGroup.Count > 0)
                {
                    Type pt = currentGroup[0].GetType();
                    object np = Activator.CreateInstance(pt, new object[] { (HashedString)home, gid });
                    currentGroup.Add(np);
                }
            }
            Debug.Log("[WHALE] batch hooked " + modFile.name + " -> group " + gid + " home=" + home);
        }
    }

    // 目标复制人爬梯时，为其单独挂上对应皮肤的 climb 覆写（仅包含 ladder_ladder_* clips）
    // 同时把 working/idle/bury 等原版 clip 重定向到鲸鱼专属 clip。
    internal static class PlayClimbPatch
    {
        static readonly string[] ladderKeys = new string[] {
            "ladder_ladder_0_1_pre", "ladder_ladder_0_1_loop", "ladder_ladder_0_1_pst",
            "ladder_ladder_0_-1_pre", "ladder_ladder_0_-1_loop", "ladder_ladder_0_-1_pst"
        };

        static bool IsWorkingClip(HashedString hs)
        {
            return hs == (HashedString)"working_pre" || hs == (HashedString)"working_loop" || hs == (HashedString)"working_pst" || hs == (HashedString)"working_pst_complete"
                || hs == (HashedString)"working_loop_one_p" || hs == (HashedString)"working_loop_two_p"
                || hs == (HashedString)"hat_pre" || hs == (HashedString)"hat_pst";
        }

        static string WorkingSuffix(HashedString hs)
        {
            if (hs == (HashedString)"working_pre") return "pre";
            if (hs == (HashedString)"working_loop") return "loop";
            if (hs == (HashedString)"working_pst" || hs == (HashedString)"working_pst_complete") return "pst";
            if (hs == (HashedString)"working_loop_one_p") return "loop_one_p";
            if (hs == (HashedString)"working_loop_two_p") return "loop_two_p";
            if (hs == (HashedString)"hat_pre") return "pre";
            if (hs == (HashedString)"hat_pst") return "pst";
            return null;
        }

        static bool IsLadderClip(HashedString hs)
        {
            for (int i = 0; i < ladderKeys.Length; i++)
                if (hs == (HashedString)ladderKeys[i]) return true;
            return false;
        }

        static readonly string[] jumpKeys = new string[] {
            "floor_floor_2_0", "floor_floor_2_-1", "climb_down_2_-1", "floor_floor_2_1",
            "floor_floor_1_-2", "floor_floor_1_-1", "floor_floor_1_2", "floor_floor_1_1",
            "floor_floor_0_1", "floor_floor_0_-1"
        };

        static string JumpName(HashedString hs)
        {
            for (int i = 0; i < jumpKeys.Length; i++)
                if (hs == (HashedString)jumpKeys[i]) return jumpKeys[i];
            return null;
        }

        // 原版 anim_loco_firepole 的全部 clip（滑竿待机 pole_idle 不在其中，由 idle 包同名覆盖）
        static readonly string[] poleKeys = new string[] {
            "floor_pole_0_0", "pole_floor_0_0", "floor_pole_0_1", "pole_floor_0_-1", "floor_pole_1_0",
            "floor_pole_0_-1", "pole_floor_0_1", "floor_pole_1_-1", "pole_floor_1_1", "pole_floor_1_0",
            "floor_pole_1_1", "pole_floor_1_-1", "pole_pole_1_0", "pole_pole_2_0", "pole_ladder_1_0",
            "pole_ladder_2_0", "ladder_pole_1_0", "ladder_pole_2_0", "pole_floor_2_1", "pole_floor_2_0",
            "pole_floor_2_-1", "floor_pole_2_1", "floor_pole_2_0", "floor_pole_2_-1",
            "pole_pole_0_1_pre", "pole_pole_0_1_loop", "pole_pole_0_1_pst",
            "pole_pole_0_-1_pre", "pole_pole_0_-1_loop", "pole_pole_0_-1_pst",
            "pole_ladder_0_-1", "ladder_pole_0_-1", "pole_ladder_0_1", "ladder_pole_0_1"
        };

        static string PoleName(HashedString hs)
        {
            for (int i = 0; i < poleKeys.Length; i++)
                if (hs == (HashedString)poleKeys[i]) return poleKeys[i];
            return null;
        }

        // 滑竿动画统一复用梯子动画：把消防杆 clip 名映射成对应的梯子 clip 名。
        // pole_pole_0_1_pre/loop/pst -> ladder_ladder_0_1_pre/loop/pst（base 包背面爬梯）
        // floor_pole_* -> floor_ladder_*；pole_floor_* -> ladder_floor_*（抓握/背面爬梯衔接）
        static string LadderAnalogForPole(string pn)
        {
            if (pn.StartsWith("pole_pole_0_")) return "ladder_ladder_" + pn.Substring("pole_pole_".Length);
            if (pn.StartsWith("floor_pole_")) return "floor_ladder_" + pn.Substring("floor_pole_".Length);
            if (pn.StartsWith("pole_floor_")) return "ladder_floor_" + pn.Substring("pole_floor_".Length);
            return null;
        }

        // 梯子上的横向/斜向跳跃与 floor↔ladder 跨格衔接（改用侧面翻越 GIF + 根位移）
        static readonly string[] ladderJumpKeys = new string[] {
            "floor_ladder_0_0", "ladder_floor_0_0", "floor_ladder_0_1", "floor_ladder_0_-1",
            "ladder_floor_0_1", "ladder_floor_0_-1",
            "floor_ladder_1_0", "floor_ladder_1_-1", "ladder_floor_1_1", "ladder_floor_1_0",
            "floor_ladder_1_1", "ladder_floor_1_-1", "ladder_ladder_1_0", "ladder_ladder_2_0",
            "ladder_floor_2_1", "ladder_floor_2_0", "ladder_floor_2_-1", "floor_ladder_2_1",
            "floor_ladder_2_0", "floor_ladder_2_-1"
        };

        static string LadderJumpName(HashedString hs)
        {
            for (int i = 0; i < ladderJumpKeys.Length; i++)
                if (hs == (HashedString)ladderJumpKeys[i]) return ladderJumpKeys[i];
            return null;
        }

        // 运载管道斜向跳跃（原版为 9 帧 2.2 倍速非循环过渡，改用侧面翻越 GIF 播放过渡）
        static readonly string[] tubeJumpKeys = new string[] {
            "tube_tube_1_1_y", "tube_tube_1_1_x", "tube_tube_1_-1_y", "tube_tube_1_-1_x",
            "tube_tube_-1_1_y", "tube_tube_-1_-1_y"
        };

        static string TubeJumpName(HashedString hs)
        {
            for (int i = 0; i < tubeJumpKeys.Length; i++)
                if (hs == (HashedString)tubeJumpKeys[i]) return tubeJumpKeys[i];
            return null;
        }

        internal static bool IsJumpDriveAnim(HashedString hs)
        {
            // 管道转弯已改为静态背面图+烘焙原版根位移/旋转，不再走运行时驱动；
            // 平地跳跃(翻越.gif)、梯子/滑竿抓握衔接仍由运行时按原版曲线推进。
            return JumpName(hs) != null || PoleName(hs) != null || LadderJumpName(hs) != null;
        }

        // 识别“已经是鲸鱼映射后的 clip 名”，用于二次 Play 时恢复驱动标记（HashedString.ToString 只有哈希，不能靠前缀字符串判断）。
        static string MappedDst(HashedString hs)
        {
            for (int i = 0; i < jumpKeys.Length; i++)
            {
                string n = "whale_jump_" + jumpKeys[i];
                if (hs == (HashedString)n) return n;
            }
            for (int i = 0; i < poleKeys.Length; i++)
            {
                string n = "whale_grip_" + poleKeys[i];
                if (hs == (HashedString)n) return n;
                string p = "whale_pole_" + poleKeys[i];
                if (hs == (HashedString)p) return p;
            }
            for (int i = 0; i < ladderJumpKeys.Length; i++)
            {
                string n = "whale_grip_" + ladderJumpKeys[i];
                if (hs == (HashedString)n) return n;
                string l = "whale_ladderjump_" + ladderJumpKeys[i];
                if (hs == (HashedString)l) return l;
            }
            return null;
        }

        // 游泳非循环过渡（跳水入水/出水/爬梯/消防杆/斜向游泳）；循环水平/垂直游泳由原版 TransitionDriver 直接推进
        static readonly string[] swimKeys = new string[] {
            "floor_swim_1_-1", "floor_swim_1_-2", "swim_swim_1_1_loop", "swim_swim_1_-1_loop",
            "swim_swim_1_0_loop", "swim_swim_0_1_loop", "swim_swim_0_-1_loop",
            "swim_floor_1_1", "swim_floor_1_2", "floor_swim_0_1", "swim_floor_0_1", "swim_floor_1_0",
            "swim_floor_0_0", "tube_swim_0_-1", "floor_shallow_swim_1_0", "floor_swim_1_0",
            "ladder_swim_0_0", "ladder_swim_0_1", "swim_ladder_0_0", "swim_ladder_0_1",
            "pole_swim_0_0", "pole_swim_0_-1", "swim_pole_0_0", "swim_pole_0_1"
        };

        static string SwimName(HashedString hs)
        {
            for (int i = 0; i < swimKeys.Length; i++)
                if (hs == (HashedString)swimKeys[i]) return swimKeys[i];
            return null;
        }

        internal static HashedString Redirect(KAnimControllerBase __instance, HashedString anim_name)
        {
            // 切回原版皮肤的复制人：完全不重定向，并清掉上一次鲸鱼动画留下的运行时驱动标记，
            // 否则原版跳跃/爬梯/游泳会被 JumpRootDriver 按旧标记继续挪动 transform（表现为原版动画抽动/瞬移）。
            MinionIdentity owner = WhaleSkins.OwnerOf(__instance);
            if (owner != null)
            {
                WhaleSkins.Skin os = WhaleSkins.GetAssigned(owner);
                if (os == null || os.id == "vanilla")
                {
                    JumpRootDriver.Clear(__instance);
                    return anim_name;
                }
                // 鲸鱼皮肤自己映射后的 whale_grip_/whale_jump_ 等 clip 二次进入 Play 时保留驱动标记；
                // 其它新动画才清掉旧标记，只有本次确实重定向到鲸鱼 clip 时再重新 Mark。
                if (JumpRootDriver.IsMapped(__instance, anim_name)) return anim_name;
                string alreadyMapped = MappedDst(anim_name);
                if (alreadyMapped != null)
                {
                    JumpRootDriver.Mark(__instance, alreadyMapped);
                    return anim_name;
                }
                JumpRootDriver.Clear(__instance);
            }
            // 每次播放前兜底：若常驻额外包被外部移掉则立刻挂回（只在复制人主控制器上做）
            MinionIdentity pid = __instance.GetComponent<MinionIdentity>();
            if (pid != null)
            {
                WhaleSkins.Skin ps = WhaleSkins.GetAssigned(pid);
                if (ps != null && ps.extras != null && ps.extras.Count > 0)
                    WhaleSkins.EnsureExtrasResident(__instance, ps);
                string jn = JumpName(anim_name);
                if (jn != null)
                {
                    HashedString jdst = new HashedString("whale_jump_" + jn);
                    bool jfound = __instance.HasAnimation(jdst);
                    KAnimFile ex3 = null;
                    if (ps != null && ps.extras != null) ps.extras.TryGetValue("extra3", out ex3);
                    Debug.Log("[WHALE] jump clip=" + jn + " on=" + __instance.gameObject.name
                        + " extra3=" + (ex3 != null && WhaleSkins.HasOverride(__instance, ex3))
                        + " dst=" + jn + "->" + jdst + " found=" + jfound);
                    if (jfound) { JumpRootDriver.Mark(__instance, "whale_jump_" + jn); return jdst; }
                }
                string pn = PoleName(anim_name);
                if (pn != null)
                {
                    // 消防杆全部复用梯子动画：
                    // 1) 竿上下攀爬 pre/loop/pst 改用 base 包的梯子背面爬梯 clip（需先挂 climb 覆写）；
                    // 2) floor↔pole 的上下/横移/斜移衔接改用与梯子完全相同的 floor↔ladder 动画。
                    string lana = LadderAnalogForPole(pn);
                    if (lana != null && ps != null)
                    {
                        if (pn.StartsWith("pole_pole_0_"))
                        {
                            if (ps.climb != null && !WhaleSkins.HasOverride(__instance, ps.climb))
                            {
                                __instance.AddAnimOverrides(ps.climb, 1000f);
                                Debug.Log("[WHALE] climb override(pole) added to " + __instance.gameObject.name + " skin=" + ps.id);
                            }
                            HashedString ldst = new HashedString(lana);
                            if (__instance.HasAnimation(ldst))
                            {
                                Debug.Log("[WHALE] pole→ladder climb clip=" + pn + " on=" + __instance.gameObject.name + " dst=" + lana);
                                return ldst;
                            }
                        }
                        else
                        {
                            string lgname = "whale_grip_" + lana;
                            HashedString lgdst = new HashedString(lgname);
                            if (__instance.HasAnimation(lgdst))
                            {
                                Debug.Log("[WHALE] pole→ladder grip clip=" + pn + " on=" + __instance.gameObject.name + " dst=" + lgname + " found=True");
                                JumpRootDriver.Mark(__instance, lgname);
                                return lgdst;
                            }
                        }
                    }
                    // 梯子/滑竿之间跳跃（杆↔杆、杆↔梯、向上/下跳）使用背面跳_抓梯（背面→背面）。
                    string gpname = "whale_grip_" + pn;
                    HashedString gpdst = new HashedString(gpname);
                    if (__instance.HasAnimation(gpdst))
                    {
                        Debug.Log("[WHALE] polegrip clip=" + pn + " on=" + __instance.gameObject.name + " dst=" + gpdst + " found=True");
                        JumpRootDriver.Mark(__instance, gpname);
                        return gpdst;
                    }
                    HashedString pdst = new HashedString("whale_pole_" + pn);
                    bool pfound = __instance.HasAnimation(pdst);
                    Debug.Log("[WHALE] pole clip=" + pn + " on=" + __instance.gameObject.name + " dst=" + pdst + " found=" + pfound);
                    if (pfound) { JumpRootDriver.Mark(__instance, "whale_pole_" + pn); return pdst; }
                }
                // 滑竿待机也复用梯子待机 clip
                if (anim_name == (HashedString)"pole_idle" || anim_name == (HashedString)"pole_idle_pst")
                {
                    HashedString lid = anim_name == (HashedString)"pole_idle" ? (HashedString)"ladder_idle" : (HashedString)"ladder_idle_pst";
                    if (__instance.HasAnimation(lid)) return lid;
                }
                string ljn = LadderJumpName(anim_name);
                if (ljn != null)
                {
                    string ljname = "whale_grip_" + ljn;
                    HashedString ljdst = new HashedString(ljname);
                    bool ljfound = __instance.HasAnimation(ljdst);
                    if (!ljfound)
                    {
                        ljname = "whale_ladderjump_" + ljn;
                        ljdst = new HashedString(ljname);
                        ljfound = __instance.HasAnimation(ljdst);
                    }
                    Debug.Log("[WHALE] laddergrip clip=" + ljn + " on=" + __instance.gameObject.name + " dst=" + ljdst + " found=" + ljfound);
                    if (ljfound) { JumpRootDriver.Mark(__instance, ljname); return ljdst; }
                }
                string tjn = TubeJumpName(anim_name);
                if (tjn != null)
                {
                    string tjname = "whale_tubejump_" + tjn;
                    HashedString tjdst = new HashedString(tjname);
                    bool tjfound = __instance.HasAnimation(tjdst);
                    Debug.Log("[WHALE] tubeturn clip=" + tjn + " on=" + __instance.gameObject.name + " dst=" + tjdst + " found=" + tjfound);
                    if (tjfound) return tjdst;
                }
                string swn = SwimName(anim_name);
                if (swn != null && ps != null)
                {
                    JumpRootDriver.Mark(__instance, swn);
                    return anim_name;
                }
            }
            // 起床伸懒腰 / 路过打招呼：react 表情播放时指向皮肤自己的 clip
            if (anim_name == (HashedString)"react")
            {
                if (WhaleSkins.IsMorningStretchActive(__instance))
                {
                    HashedString sdst = new HashedString("whale_stretch_react");
                    if (__instance.HasAnimation(sdst)) return sdst;
                }
                string ac = WhaleSkins.GetAppreciationClip(__instance);
                if (ac != null)
                {
                    HashedString adst = new HashedString(ac);
                    if (__instance.HasAnimation(adst)) return adst;
                }
                string gc = WhaleSkins.GetGreetingClip(__instance);
                if (gc != null)
                {
                    HashedString gdst = new HashedString(gc);
                    if (__instance.HasAnimation(gdst)) return gdst;
                }
                if (WhaleSkins.IsAnyReactionActive(__instance))
                {
                    HashedString idst = new HashedString("idle_emote");
                    if (__instance.HasAnimation(idst)) return idst;
                }
            }
            // 合并基础包里的埋地 clip 改名为 whale_bury_pre，埋地激活时把 working_pre 指过去
            if (anim_name == (HashedString)"working_pre" && WhaleSkins.IsBuryActive(__instance))
            {
                MinionIdentity bid = WhaleSkins.OwnerOf(__instance);
                if (bid != null)
                {
                    WhaleSkins.Skin bs = WhaleSkins.GetAssigned(bid);
                    if (bs != null && bs.bury != null)
                        return (HashedString)"whale_bury_pre";
                }
            }
            if (anim_name == (HashedString)"idle_pre" || anim_name == (HashedString)"idle_default" || anim_name == (HashedString)"idle_pst")
            {
                string iv = WhaleSkins.GetIdleVariant(__instance);
                if (iv != null)
                {
                    // 注意：HashedString.ToString() 返回 "0x..." 哈希值，不能拿来拼 clip 名
                    string isuf = anim_name == (HashedString)"idle_pre" ? "pre"
                        : (anim_name == (HashedString)"idle_default" ? "default" : "pst");
                    HashedString ipref = new HashedString("whale_" + iv + "_idle_" + isuf);
                    if (__instance.HasAnimation(ipref)) return ipref;
                }
            }
            if (IsWorkingClip(anim_name))
            {
                string wsuf = WorkingSuffix(anim_name);
                string cat = WhaleSkins.GetInteractCategory(__instance);
                if (cat != null && wsuf != null)
                {
                    HashedString pref = new HashedString("whale_" + cat + "_working_" + wsuf);
                    if (__instance.HasAnimation(pref)) return pref;
                }
            }
            if (IsLadderClip(anim_name))
            {
                MinionIdentity id = __instance.GetComponent<MinionIdentity>();
                if (id != null)
                {
                    WhaleSkins.Skin s = WhaleSkins.GetAssigned(id);
                    if (s != null && s.climb != null && !WhaleSkins.HasOverride(__instance, s.climb))
                    {
                        __instance.AddAnimOverrides(s.climb, 1000f);
                        Debug.Log("[WHALE] climb override added to " + id.GetProperName() + " skin=" + s.id + " ctrl=" + __instance.gameObject.name + " cur=" + anim_name);
                    }
                }
            }
            return anim_name;
        }
    }

    [HarmonyPatch(typeof(KAnimControllerBase), "Play", new Type[] { typeof(HashedString), typeof(KAnim.PlayMode), typeof(float), typeof(float) })]
    internal static class PlaySinglePatch
    {
        static void Prefix(KAnimControllerBase __instance, ref HashedString anim_name)
        {
            try { anim_name = PlayClimbPatch.Redirect(__instance, anim_name); }
            catch (Exception e) { Debug.Log("[WHALE] play single err " + e.Message); }
        }
    }

    // 工作类动画（街机 working_pre/working_loop_one_p、跳舞、地质调谐仪、机器操作等）
    // 由 StandardWorker 通过 Play(HashedString[]) 播放，必须额外拦截数组重载，否则会绕过单字重载的重定向。
    [HarmonyPatch(typeof(KAnimControllerBase), "Play", new Type[] { typeof(HashedString[]), typeof(KAnim.PlayMode) })]
    internal static class PlayArrayPatch
    {
        static void Prefix(KAnimControllerBase __instance, ref HashedString[] anim_names)
        {
            try
            {
                if (anim_names == null || anim_names.Length == 0) return;
                HashedString[] mapped = null;
                for (int i = 0; i < anim_names.Length; i++)
                {
                    HashedString orig = anim_names[i];
                    HashedString dst = PlayClimbPatch.Redirect(__instance, orig);
                    if (dst != orig)
                    {
                        if (mapped == null) mapped = (HashedString[])anim_names.Clone();
                        mapped[i] = dst;
                    }
                }
                if (mapped != null) anim_names = mapped;
            }
            catch (Exception e) { Debug.Log("[WHALE] play array err " + e.Message); }
        }
    }

    // 跳跃/翻越/消防杆跳动的贴图动画改为原地播放，由这里按动画进度把整只复制人从起点平滑移动到目标格，
    // 不再依赖动画自带根位移（原版/烘焙位移在某些情况下只显示原地后瞬移）。
    internal static class JumpRootDriver
    {
        sealed class Track
        {
            public HashedString anim;
            public int x, y;
            public Vector3 start;
            public Vector3 target;
            public float pct0;
            public float lastPct;
            public int lastFrame = -1;
            public bool loggedStart, loggedEnd;
        }

        static readonly ConditionalWeakTable<TransitionDriver, Track> tracks = new ConditionalWeakTable<TransitionDriver, Track>();
        static readonly ConditionalWeakTable<KAnimControllerBase, string> activeClip = new ConditionalWeakTable<KAnimControllerBase, string>();
        static readonly FieldInfo fNav = typeof(TransitionDriver).GetField("navigator", BindingFlags.Instance | BindingFlags.NonPublic);
        static readonly FieldInfo fTarget = typeof(TransitionDriver).GetField("targetPos", BindingFlags.Instance | BindingFlags.NonPublic);

        public static void Mark(KAnimControllerBase c, string dstName)
        {
            if (c == null || dstName == null) return;
            activeClip.Remove(c);
            activeClip.Add(c, dstName);
        }

        public static void Clear(KAnimControllerBase c)
        {
            if (c == null) return;
            activeClip.Remove(c);
        }

        // 队列里的鲸鱼映射 clip 真正开始播放时，引擎内部可能再次走 Play（传入的已经是 whale_* 名字）。
        // 这时要保留原来的驱动标记，不能让 Redirect 开头的 Clear 把它清掉，否则跳跃/爬杆过渡只播原地动画后瞬移。
        public static bool IsMapped(KAnimControllerBase c, HashedString anim)
        {
            string dst;
            if (c == null) return false;
            if (!activeClip.TryGetValue(c, out dst) || string.IsNullOrEmpty(dst)) return false;
            return anim == (HashedString)dst;
        }

        public static void Tick(TransitionDriver td)
        {
            if (td == null || fNav == null) return;
            try
            {
                Navigator nav = fNav.GetValue(td) as Navigator;
                if (nav == null || nav.animController == null || nav.transform == null) return;
                string dst;
                if (!activeClip.TryGetValue(nav.animController, out dst) || dst == null) return;
                Navigator.ActiveTransition tr = td.GetTransition;
                if (tr == null || tr.isLooping) return;
                bool isJump = PlayClimbPatch.IsJumpDriveAnim(tr.anim);
                bool isSwim = tr.start == NavType.Swim || tr.end == NavType.Swim;
                if (!isJump && !isSwim) return;
                KAnim.Anim cur = nav.animController.CurrentAnim;
                if (cur == null) return;
                Vector3 target = (fTarget != null) ? (Vector3)fTarget.GetValue(td)
                    : new Vector3(nav.transform.position.x + tr.x * 200f, nav.transform.position.y + tr.y * 200f, nav.transform.position.z);
                float rawPct = nav.animController.GetPositionPercent();
                if (float.IsNaN(rawPct) || rawPct < 0f) rawPct = 0f;
                rawPct = Mathf.Clamp01(rawPct);
                float pct = rawPct;
                if (isSwim)
                {
                    // 游泳位移进度：
                    // 1) 带 preAnim（斜向游泳 12 帧转身 + 34 帧主游）时，把整段 46 帧当作一个连续进度，
                    //    转身阶段也平滑推进一部分位移，避免先停顿再突然起步的卡顿；
                    // 2) GetPositionPercent 到最后一帧通常只到 0.97~0.98，按 0.96 归一化让位移在动画结束前正好落点，
                    //    避免结束后 EndTransition 再补跳一下。
                    float endNorm = Mathf.Clamp01(rawPct / 0.96f);
                    bool hasPre = tr.preAnim != (HashedString)"";
                    KAnim.Anim preA = hasPre ? nav.animController.GetAnim(tr.preAnim) : null;
                    KAnim.Anim mainA = nav.animController.GetAnim(tr.anim);
                    if (hasPre && preA != null && mainA != null)
                    {
                        float preDur = (float)preA.numFrames / Mathf.Max(1f, preA.frameRate);
                        float mainDur = (float)mainA.numFrames / Mathf.Max(1f, mainA.frameRate);
                        float total = Mathf.Max(0.0001f, preDur + mainDur);
                        float preW = preDur / total;
                        if ((HashedString)cur.name == tr.preAnim)
                            pct = Mathf.Clamp01(preW * endNorm);
                        else if ((HashedString)cur.name == tr.anim)
                            pct = Mathf.Clamp01(preW + (1f - preW) * endNorm);
                        else
                            pct = endNorm;
                    }
                    else if (hasPre)
                    {
                        // 取不到 clip 元数据时按原版 12 帧转身 + 34 帧主游的时长占比兜底
                        const float preW = 12f / 46f;
                        if ((HashedString)cur.name == tr.preAnim)
                            pct = Mathf.Clamp01(preW * endNorm);
                        else if ((HashedString)cur.name == tr.anim)
                            pct = Mathf.Clamp01(preW + (1f - preW) * endNorm);
                        else
                            pct = endNorm;
                    }
                    else
                    {
                        pct = endNorm;
                    }
                }
                else
                {
                    // 非游泳（跳跃/梯子/滑竿）保留原有逐帧 pct，仅在有 preAnim 时等待主 clip。
                    if (tr.preAnim != (HashedString)"" && (HashedString)cur.name == tr.preAnim) return;
                }
                Track tk;
                bool fresh = !tracks.TryGetValue(td, out tk) || tk == null
                    || tk.anim != tr.anim || tk.x != tr.x || tk.y != tr.y
                    || (tk.target - target).sqrMagnitude > 1f;
                if (!fresh && pct + 0.2f < tk.lastPct) fresh = true;
                if (fresh)
                {
                    Track ntk = new Track();
                    ntk.anim = tr.anim;
                    ntk.x = tr.x;
                    ntk.y = tr.y;
                    ntk.start = nav.transform.position;
                    ntk.target = target;
                    // 不再把首帧 pct 记作 pct0：那会让每段过渡的第一帧位移为 0（每个格子顿一下）。
                    // 直接从当前 pct 开始推进，上一段结束位置就是本段起点，连续无停顿。
                    ntk.pct0 = 0f;
                    ntk.lastPct = pct;
                    tracks.Remove(td);
                    tracks.Add(td, ntk);
                    tk = ntk;
                }
                // 同帧可能同时命中 UpdateTransition 与 SimEveryTick 两个补丁，只移动一次
                if (tk.lastFrame == Time.frameCount) return;
                tk.lastFrame = Time.frameCount;
                tk.lastPct = pct;
                float u = (pct - tk.pct0) / Mathf.Max(0.0001f, 1f - tk.pct0);
                if (u < 0f) u = 0f; else if (u > 1f) u = 1f;
                Vector3 np;
                float[] cu;
                if (MotionCurves.Bank.TryGetValue(tr.anim, out cu) && cu != null && cu.Length >= 4)
                {
                    // 用原版 snapto_pivot 的逐帧根位移曲线（0..1 归一化）映射到起点→目标格，
                    // 保留原版的起步蓄力、中段快速跃起/滞空、末端落地缓冲节奏。
                    int n = cu.Length / 2;
                    float f = u * (n - 1);
                    int i0 = (int)f;
                    if (i0 < 0) i0 = 0;
                    if (i0 > n - 2) i0 = n - 2;
                    float a = f - i0;
                    if (a < 0f) a = 0f; else if (a > 1f) a = 1f;
                    float ux = cu[i0 * 2] * (1f - a) + cu[(i0 + 1) * 2] * a;
                    float uy = cu[i0 * 2 + 1] * (1f - a) + cu[(i0 + 1) * 2 + 1] * a;
                    np = new Vector3(tk.start.x + (tk.target.x - tk.start.x) * ux,
                                     tk.start.y + (tk.target.y - tk.start.y) * uy,
                                     tk.start.z + (tk.target.z - tk.start.z) * u);
                }
                else
                {
                    np = Vector3.Lerp(tk.start, tk.target, u);
                }
                nav.transform.position = np;
                if (!tk.loggedStart)
                {
                    tk.loggedStart = true;
                    Debug.Log("[WHALE] jump drive start anim=" + tr.anim.ToString() + " cur=" + cur.name
                        + " dst=" + dst + " swim=" + isSwim + " pct=" + u.ToString("F2")
                        + " start=" + tk.start.x.ToString("F0") + "," + tk.start.y.ToString("F0")
                        + " target=" + tk.target.x.ToString("F0") + "," + tk.target.y.ToString("F0"));
                }
                if (!tk.loggedEnd && u >= 0.98f)
                {
                    tk.loggedEnd = true;
                    Debug.Log("[WHALE] jump drive end anim=" + tr.anim.ToString() + " cur=" + cur.name + " pct=" + u.ToString("F2"));
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] jump root tick err " + e.Message); }
        }
    }

    [HarmonyPatch(typeof(TransitionDriver), "UpdateTransition", new Type[] { typeof(float) })]
    internal static class TransitionDriverJumpPatch
    {
        static void Postfix(TransitionDriver __instance)
        {
            JumpRootDriver.Tick(__instance);
        }
    }

    // 兜底：即便 UpdateTransition 被引擎优化掉补丁，Naviagtor 每 tick 仍会走到这里驱动一次
    [HarmonyPatch(typeof(Navigator), "SimEveryTick")]
    internal static class NavigatorJumpTickPatch
    {
        static void Postfix(Navigator __instance)
        {
            try
            {
                if (__instance != null && __instance.transitionDriver != null)
                    JumpRootDriver.Tick(__instance.transitionDriver);
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] nav jump tick err " + e.Message); }
        }
    }

    // 移动状态机的非循环过渡（跳跃/翻越/落地等）走 TransitionDriver -> Play("") + Queue(transition.anim)，
    // 这里同样重定向并做常驻包兜底。
    [HarmonyPatch(typeof(KAnimControllerBase), "Queue", new Type[] { typeof(HashedString), typeof(KAnim.PlayMode), typeof(float), typeof(float) })]
    internal static class QueuePatch
    {
        static void Prefix(KAnimControllerBase __instance, ref HashedString anim_name)
        {
            try { anim_name = PlayClimbPatch.Redirect(__instance, anim_name); }
            catch (Exception e) { Debug.Log("[WHALE] queue err " + e.Message); }
        }
    }

    // 读档/生成时按已保存的分配自动恢复皮肤（否则重启后外观回原版，下拉却仍显示上次的值）
    [HarmonyPatch(typeof(MinionIdentity), "OnSpawn")]
    internal static class MinionSpawnSkinPatch
    {
        static void Postfix(MinionIdentity __instance)
        {
            try
            {
                if (__instance == null) return;
                string sid = WhaleSkins.GetAssignedId(__instance);
                if (sid != "vanilla") WhaleSkins.Apply(__instance, sid);
            }
            catch (Exception e) { Debug.Log("[WHALE] spawn auto-apply err " + e.Message); }
        }
    }
    // 目标复制人做 bury（Workable 给它挂原版 anim_bury_dupe_kanim）时，用自制 bury 覆写压过 working_pre
    [HarmonyPatch(typeof(KAnimControllerBase), "AddAnimOverrides")]
    internal static class AddOverridePatch
    {
        static bool Prefix(KAnimControllerBase __instance, ref KAnimFile __0, ref float __1)
        {
            try
            {
                KAnimFile rep = WhaleSkins.GetEquipOverride(__instance, __0);
                if (rep != null)
                {
                    // 装备动画不由原版 anim_equip_clothing 提供：常驻 extra 包已经含 whale_equip_working_*，
                    // 这里只记录“正在穿装备”状态并跳过原版文件（省一个 atlas）。
                    // 注意不能把常驻 extra 包本身再作为 equip 替身加进去，否则穿完装备移除覆写时会把整个 extra1 卸掉。
                    WhaleSkins.SetEquipActive(__instance, true);
                    MinionIdentity eid = __instance.GetComponent<MinionIdentity>();
                    if (eid != null)
                    {
                        WhaleSkins.Skin es = WhaleSkins.GetAssigned(eid);
                        if (es != null && es.extras != null) WhaleSkins.EnsureExtrasResident(__instance, es);
                    }
                    return false;
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] equip add redirect err " + e.Message); }
            return true;
        }

        static void Postfix(KAnimControllerBase __instance, KAnimFile __0)
        {
            try
            {
                if (__0 == null) return;
                if (__0.name.StartsWith("skin_", StringComparison.OrdinalIgnoreCase)) return;
                MinionIdentity id = WhaleSkins.OwnerOf(__instance);
                if (id == null) return;
                WhaleSkins.Skin s = WhaleSkins.GetAssigned(id);
                if (s == null) return;
                if (__0.name == "anim_bury_dupe_kanim")
                {
                    if (s.bury == null || WhaleSkins.HasOverride(__instance, s.bury)) return;
                    __instance.AddAnimOverrides(s.bury, 10f);
                    Debug.Log("[WHALE] bury override added to " + id.GetProperName() + " skin=" + s.id);
                }
                WhaleSkins.AddExtrasForVanilla(__instance, s, __0.name);
            }
            catch (Exception e) { Debug.Log("[WHALE] add override patch err " + e.Message); }
        }
    }

    [HarmonyPatch(typeof(KAnimControllerBase), "RemoveAnimOverrides")]
    internal static class RemoveOverridePatch
    {
        static bool Prefix(KAnimControllerBase __instance, ref KAnimFile __0)
        {
            try
            {
                KAnimFile rep = WhaleSkins.GetEquipOverride(__instance, __0);
                if (rep != null)
                {
                    // 添加时已跳过原版 equip 文件，移除时也不能去动常驻 extra 包（rep 就是 extra1）
                    WhaleSkins.SetEquipActive(__instance, false);
                    return false;
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] equip remove redirect err " + e.Message); }
            return true;
        }

        static void Postfix(KAnimControllerBase __instance, KAnimFile __0)
        {
            try
            {
                if (__0 == null) return;
                if (__0.name.StartsWith("skin_", StringComparison.OrdinalIgnoreCase)) return;
                MinionIdentity id = WhaleSkins.OwnerOf(__instance);
                if (id == null) return;
                WhaleSkins.Skin s = WhaleSkins.GetAssigned(id);
                if (s == null) return;
                if (__0.name == "anim_bury_dupe_kanim")
                {
                    // 合并基础包始终挂在控制器上（含 idle/walk/pole），移除埋地原版覆写时不能把整个基础包移除
                    if (s.bury != null && s.bury != s.idle && WhaleSkins.HasOverride(__instance, s.bury))
                        __instance.RemoveAnimOverrides(s.bury);
                }
                WhaleSkins.RemoveExtrasForVanilla(__instance, s, __0.name);
            }
            catch (Exception e) { Debug.Log("[WHALE] remove override patch err " + e.Message); }
        }
    }

    // 鲸鱼皮肤的新挖掘/收获动画自带蓝白小镐子，不再叠加原版通过 SnapOn 覆盖到 snapTo_rgtHand 的粉色手持工具。
    // 挂点符号本身保留（仍显示空挂点），原版挖掘激光线可以继续追踪手部位置。
    [HarmonyPatch(typeof(SnapOn), "DoAttachSnapOn")]
    internal static class SkipVanillaHandToolPatch
    {
        static bool loggedSkip;
        static bool Prefix(SnapOn __instance, SnapOn.SnapPoint point)
        {
            try
            {
                if (__instance == null || point == null) return true;
                if (point.overrideSymbol != (HashedString)"snapTo_rgtHand") return true;
                // 普通挖掘 dig、资深矿工 specialistdig、收获 harvest/tend、拾取/搬运 pickup/store、
                // 建造 build 都隐藏原版工具（这些动作的自绘工具已经画在人物动画里）。
                if (point.context != (HashedString)"dig" && point.context != (HashedString)"specialistdig"
                    && point.context != (HashedString)"harvest" && point.context != (HashedString)"tend"
                    && point.context != (HashedString)"pickup" && point.context != (HashedString)"store"
                    && point.context != (HashedString)"build") return true;
                KAnimControllerBase c = __instance.GetComponent<KAnimControllerBase>();
                MinionIdentity id = WhaleSkins.OwnerOf(c);
                if (id == null) return true;
                string sid = WhaleSkins.GetAssignedId(id); if (sid == "vanilla") return true;
                if (c != null) c.SetSymbolVisiblity(point.overrideSymbol, true);
                if (!loggedSkip) { loggedSkip = true; Debug.Log("[WHALE] skip vanilla hand tool ctx=" + point.context); }
                return false;
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] skip hand tool err " + e.Message); return true; }
        }
    }

    // 收获/照料与远程建造都复用 MultitoolController 的通用动作名；对 DeepSeek 皮肤分别改用
    // 专属的挥镰刀收获动画与向前建造开枪动画。MultitoolController 在调用 GetAnimationStrings 前
    // 已把 AnimEventHandler 上下文设成工作类型，这里据此区分。
    [HarmonyPatch(typeof(MultitoolController), "GetAnimationStrings")]
    internal static class CustomMultitoolAnimPatch
    {
        static bool loggedHarvest;
        static bool loggedBuild;
        static bool loggedPickup;
        static bool loggedStore;
        static string Dir5Base(Workable workable, WorkerBase worker, string prefix)
        {
            try
            {
                if (workable == null || worker == null) return prefix + "_fwd";
                Vector3 target = workable.GetTargetPoint();
                Vector3 source = worker.transform.GetPosition();
                source.y += 0.7f;
                Vector2 n = new Vector2(target.x - source.x, target.y - source.y);
                if (n.sqrMagnitude < 1e-6f) return prefix + "_fwd";
                n.Normalize();
                float ang = Vector2.Angle(new Vector2(0f, -1f), n);
                int idx = (int)(Mathf.Lerp(0f, 1f, ang / 180f) * 5f);
                if (idx < 0) idx = 0; if (idx > 4) idx = 4;
                switch (idx)
                {
                    case 0: return prefix + "_dn";
                    case 1: return prefix + "_diag_dn";
                    case 3: return prefix + "_diag_up";
                    case 4: return prefix + "_up";
                    default: return prefix + "_fwd";
                }
            }
            catch { return prefix + "_fwd"; }
        }
        static string BuildBase(Workable workable, WorkerBase worker)
        {
            try
            {
                if (workable == null || worker == null) return "whale_build_fwd";
                Vector3 target = workable.GetTargetPoint();
                Vector3 source = worker.transform.GetPosition();
                source.y += 0.7f;
                Vector2 n = new Vector2(target.x - source.x, target.y - source.y);
                if (n.sqrMagnitude < 1e-6f) return "whale_build_fwd";
                n.Normalize();
                float ang = Vector2.Angle(new Vector2(0f, -1f), n);
                int idx = (int)(Mathf.Lerp(0f, 1f, ang / 180f) * 5f);
                if (idx < 0) idx = 0; if (idx > 4) idx = 4;
                switch (idx)
                {
                    case 0: return "whale_build_dn";
                    case 1: return "whale_build_dn";
                    case 3: return "whale_build_up";
                    case 4: return "whale_build_up";
                    default: return "whale_build_fwd";
                }
            }
            catch { return "whale_build_fwd"; }
        }
        static void Postfix(Workable workable, WorkerBase worker, ref string[] __result)
        {
            try
            {
                if (worker == null || __result == null || __result.Length < 3) return;
                AnimEventHandler eh = worker.GetComponent<AnimEventHandler>();
                if (eh == null) return;
                HashedString ctx = eh.GetContext();
                bool isHarvest = ctx == (HashedString)"harvest" || ctx == (HashedString)"tend";
                bool isBuild = ctx == (HashedString)"build";
                bool isPickup = ctx == (HashedString)"pickup";
                bool isStore = ctx == (HashedString)"store";
                if (!isHarvest && !isBuild && !isPickup && !isStore) return;
                KAnimControllerBase c = worker.GetComponent<KAnimControllerBase>();
                MinionIdentity id = WhaleSkins.OwnerOf(c);
                if (id == null || WhaleSkins.GetAssignedId(id) == "vanilla") return;
                WhaleSkins.Skin sk = WhaleSkins.GetAssigned(id);
                if (sk == null) return;
                WhaleSkins.EnsureExtrasResident(c, sk);
                string baseName;
                if (isBuild) baseName = BuildBase(workable, worker);
                else if (isHarvest) baseName = "whale_harvest";
                else if (isPickup) baseName = Dir5Base(workable, worker, "whale_pickup");
                else baseName = Dir5Base(workable, worker, "whale_store");
                HashedString pre = (HashedString)(baseName + "_pre");
                HashedString loop = (HashedString)(baseName + "_loop");
                HashedString pst = (HashedString)(baseName + "_pst");
                if (isPickup || isStore)
                {
                    // 兜底回退到同动作的向前方向，避免异常目标角度导致没有可用 clip 时退回原版。
                    if (!c.HasAnimation(pre) || !c.HasAnimation(loop) || !c.HasAnimation(pst))
                    {
                        baseName = (isPickup ? "whale_pickup" : "whale_store") + "_fwd";
                        pre = (HashedString)(baseName + "_pre");
                        loop = (HashedString)(baseName + "_loop");
                        pst = (HashedString)(baseName + "_pst");
                    }
                }
                else if (isBuild && baseName != "whale_build_fwd"
                    && (!c.HasAnimation(pre) || !c.HasAnimation(loop) || !c.HasAnimation(pst)))
                {
                    baseName = "whale_build_fwd";
                    pre = (HashedString)(baseName + "_pre");
                    loop = (HashedString)(baseName + "_loop");
                    pst = (HashedString)(baseName + "_pst");
                }
                if (!c.HasAnimation(pre) || !c.HasAnimation(loop) || !c.HasAnimation(pst)) return;
                __result = new string[3] { baseName + "_pre", baseName + "_loop", baseName + "_pst" };
                if (isBuild)
                {
                    if (!loggedBuild) { loggedBuild = true; Debug.Log("[WHALE] build anim -> " + baseName + " ctx=" + ctx); }
                }
                else if (isHarvest)
                {
                    if (!loggedHarvest) { loggedHarvest = true; Debug.Log("[WHALE] harvest anim -> slash clips ctx=" + ctx); }
                }
                else if (isPickup)
                {
                    if (!loggedPickup) { loggedPickup = true; Debug.Log("[WHALE] pickup anim -> " + baseName + " ctx=" + ctx); }
                }
                else if (isStore)
                {
                    if (!loggedStore) { loggedStore = true; Debug.Log("[WHALE] store anim -> " + baseName + " ctx=" + ctx); }
                }
            }
            catch (Exception e) { Debug.LogWarning("[WHALE] custom multitool anim err " + e.Message); }
        }
    }

    // 注：原版挖掘/收获/建造等手持工具由 SnapOn 覆盖到角色的 snapTo_rgtHand 挂点符号上，
    // 工具显示在人物前面依赖该挂点在动画元素列表里排在主体之前（见 tools/build_extra_packs.py）。
}
