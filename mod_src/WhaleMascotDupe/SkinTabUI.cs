using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using HarmonyLib;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace WhaleMascotDupe
{
    // 在复制人右侧详情页的“蓝图”页签后新增“皮肤”页签：
    // 只用一个干净的白色面板 + 三列卡片网格（参考蓝图下半部分的卡片框），显示皮肤待机图，点击切换皮肤。
    public static class WhaleSkinTab
    {
        public const DetailsScreen.SidescreenTabTypes TabType = (DetailsScreen.SidescreenTabTypes)4;
        const BindingFlags F = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;

        static DetailsScreen host;
        static DetailsScreen.SidescreenTab tab;
        static GameObject body;
        static RectTransform gridRoot;
        static GridLayoutGroup grid;
        static GameObject cardPrefab;
        static GameObject labelTemplate;
        static MinionIdentity currentId;
        static readonly Dictionary<string, Sprite> iconCache = new Dictionary<string, Sprite>();
        static readonly Dictionary<string, MultiToggle> cardToggles = new Dictionary<string, MultiToggle>();
        static readonly List<GameObject> spawnedCards = new List<GameObject>();
        static bool installed;

        [HarmonyPatch(typeof(DetailsScreen), "OnPrefabInit")]
        internal static class DetailsScreenPrefabInitPatch
        {
            static void Postfix(DetailsScreen __instance)
            {
                try { Install(__instance); }
                catch (Exception e) { Debug.LogWarning("[WHALE] skin tab install err " + e); }
            }
        }

        [HarmonyPatch(typeof(DetailsScreen), "SelectSideScreenTab")]
        internal static class DetailsScreenSelectTabPatch
        {
            static void Postfix(DetailsScreen __instance)
            {
                try { OnScreenChanged(__instance); }
                catch (Exception e) { Debug.LogWarning("[WHALE] skin tab select err " + e.Message); }
            }
        }

        [HarmonyPatch(typeof(DetailsScreen), "Refresh", new Type[] { typeof(GameObject) })]
        internal static class DetailsScreenRefreshPatch
        {
            static void Postfix(DetailsScreen __instance, GameObject go)
            {
                try { OnScreenChanged(__instance); }
                catch (Exception e) { Debug.LogWarning("[WHALE] skin tab refresh err " + e.Message); }
            }
        }

        static object GetField(object obj, string name)
        {
            if (obj == null) return null;
            for (Type t = obj.GetType(); t != null; t = t.BaseType)
            {
                FieldInfo fi = t.GetField(name, F);
                if (fi != null) return fi.GetValue(obj);
            }
            return null;
        }

        static DetailsScreen.SidescreenTabTypes GetSelectedTab(DetailsScreen ds)
        {
            object v = GetField(ds, "selectedSidescreenTabID");
            if (v is DetailsScreen.SidescreenTabTypes) return (DetailsScreen.SidescreenTabTypes)v;
            return DetailsScreen.SidescreenTabTypes.Config;
        }

        public static void Install(DetailsScreen ds)
        {
            if (installed || ds == null) return;

            var tabsField = typeof(DetailsScreen).GetField("sidescreenTabs", F);
            var tabs = tabsField.GetValue(ds) as DetailsScreen.SidescreenTab[];
            if (tabs == null) return;
            for (int i = 0; i < tabs.Length; i++)
                if (tabs[i].type == TabType) return;

            DetailsScreen.SidescreenTab blue = ds.GetTabOfType(DetailsScreen.SidescreenTabTypes.Blueprints);
            if (blue == null || blue.bodyInstance == null) return;
            GameObject blueBody = blue.bodyInstance;

            CosmeticsPanel blueCp = blueBody.GetComponentInChildren<CosmeticsPanel>(true);
            FacadeSelectionPanel blueSel = blueBody.GetComponentInChildren<FacadeSelectionPanel>(true);
            if (blueCp == null || blueSel == null) { Debug.LogWarning("[WHALE] skin tab: blueprint template missing panel refs"); return; }

            cardPrefab = GetField(blueSel, "togglePrefab") as GameObject;
            LocText nameSrc = GetField(blueCp, "nameLabel") as LocText;
            if (nameSrc != null) labelTemplate = nameSrc.gameObject;
            if (cardPrefab == null) { Debug.LogWarning("[WHALE] skin tab: blueprint card prefab missing"); return; }

            // 新建一个干净的页签面板（不克隆蓝图面板，避免继承其上半部分布局/滚动容器）
            // 注意：不能在 OnPrefabInit 时拷贝 blueBody 的 RectTransform（此时布局尚未结算，宽度可能是 0，
            // 导致面板偏移到详情栏左侧、卡片跑出面板）。这里直接锚定铺满父容器。
            GameObject bodyGo = new GameObject("Skin Tab - body instance", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            RectTransform bodyRt = bodyGo.GetComponent<RectTransform>();
            bodyRt.SetParent(blueBody.transform.parent, false);
            bodyRt.anchorMin = Vector2.zero;
            bodyRt.anchorMax = Vector2.one;
            bodyRt.pivot = new Vector2(0.5f, 0.5f);
            bodyRt.offsetMin = Vector2.zero;
            bodyRt.offsetMax = Vector2.zero;
            bodyRt.localScale = Vector3.one;
            bodyRt.SetSiblingIndex(blueBody.transform.GetSiblingIndex() + 1);
            Image bg = bodyGo.GetComponent<Image>();
            bg.color = Color.white;
            bg.raycastTarget = true;

            LayoutElement bodyLe = bodyGo.AddComponent<LayoutElement>();
            bodyLe.minHeight = 146f;
            bodyLe.preferredHeight = 146f;
            bodyLe.flexibleWidth = 1f;

            GameObject gridGo = new GameObject("SkinGrid", typeof(RectTransform), typeof(GridLayoutGroup));
            gridRoot = gridGo.GetComponent<RectTransform>();
            gridRoot.SetParent(bodyGo.transform, false);
            gridRoot.anchorMin = new Vector2(0f, 1f);
            gridRoot.anchorMax = new Vector2(1f, 1f);
            gridRoot.pivot = new Vector2(0.5f, 1f);
            gridRoot.anchoredPosition = new Vector2(0f, -8f);
            gridRoot.sizeDelta = new Vector2(-16f, 126f);
            gridRoot.localScale = Vector3.one;

            grid = gridGo.GetComponent<GridLayoutGroup>();
            grid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            grid.constraintCount = 3;
            grid.cellSize = new Vector2(80f, 118f);
            grid.spacing = new Vector2(6f, 8f);
            grid.padding = new RectOffset(2, 2, 2, 2);
            grid.childAlignment = TextAnchor.UpperLeft;

            body = bodyGo;

            // 新建 DetailsScreen 页签，追加在“蓝图”后面
            var st = new DetailsScreen.SidescreenTab();
            st.type = TabType;
            st.Title_Key = "STRINGS.UI.DETAILTABS.DETAILS.NAME";
            st.Tooltip_Key = "STRINGS.UI.DETAILTABS.DETAILS.TOOLTIP";
            st.Icon = Assets.GetSprite("icon_inventory_equipment");
            st.OverrideBody = bodyGo;
            st.ValidateTargetCallback = delegate(GameObject target, DetailsScreen.SidescreenTab _tab)
            {
                return target != null && target.GetComponent<MinionIdentity>() != null;
            };

            GameObject originalTab = GetField(ds, "original_tab") as GameObject;
            GameObject originalBody = GetField(ds, "original_tab_body") as GameObject;
            if (originalTab == null || originalBody == null) { Debug.LogWarning("[WHALE] skin tab: original tab refs missing"); return; }

            bodyGo.SetActive(false);
            st.Initiate(originalTab, originalBody, delegate(DetailsScreen.SidescreenTab clicked)
            {
                ds.SelectSideScreenTab(clicked.type);
            });

            if (st.tabInstance != null)
            {
                st.tabInstance.name = "SKIN Tab Instance";
                HierarchyReferences thr = st.tabInstance.GetComponent<HierarchyReferences>();
                if (thr != null)
                {
                    LocText lbl = thr.TryGetReference<LocText>("label");
                    if (lbl != null) lbl.SetText("皮肤");
                    Image ic = thr.TryGetReference<Image>("icon");
                    if (ic != null) ic.sprite = Assets.GetSprite("icon_inventory_equipment");
                }
                ToolTip ttip = st.tabInstance.GetComponent<ToolTip>();
                if (ttip != null) ttip.SetSimpleTooltip("选择该复制人的皮肤");
                if (blue.tabInstance != null)
                    st.tabInstance.transform.SetSiblingIndex(blue.tabInstance.transform.GetSiblingIndex() + 1);
            }

            var arr = new DetailsScreen.SidescreenTab[tabs.Length + 1];
            Array.Copy(tabs, arr, tabs.Length);
            arr[tabs.Length] = st;
            tabsField.SetValue(ds, arr);

            tab = st;
            host = ds;
            installed = true;
            Debug.Log("[WHALE] skin tab installed (after Blueprints), skins=" + WhaleSkins.All.Count);
        }

        static void ApplyPanelHeight(int rows)
        {
            try
            {
                if (rows < 1) rows = 1;
                float cellH = (grid != null ? grid.cellSize.y : 118f) + (grid != null ? grid.spacing.y : 8f);
                float gridH = rows * cellH - (grid != null ? grid.spacing.y : 8f) + 4f;
                float bodyH = Mathf.Min(454f, gridH + 16f);
                if (body != null)
                {
                    LayoutElement le = body.GetComponent<LayoutElement>();
                    if (le == null) le = body.AddComponent<LayoutElement>();
                    le.minHeight = bodyH;
                    le.preferredHeight = bodyH;
                }
                if (gridRoot != null)
                {
                    gridRoot.sizeDelta = new Vector2(-16f, gridH + 2f);
                }
            }
            catch { }
        }

        static void OnScreenChanged(DetailsScreen ds)
        {
            if (!installed || ds == null || tab == null) return;
            try { tab.SetNoConfigMessageVisibility(false); } catch { }
            if (GetSelectedTab(ds) != TabType) return;
            Bind(ds.target);
            if (body != null && body.activeSelf)
            {
                RectTransform rt = body.GetComponent<RectTransform>();
                if (rt != null) LayoutRebuilder.ForceRebuildLayoutImmediate(rt);
            }
        }

        static void Bind(GameObject target)
        {
            if (!WhaleSkins.Ready) return;
            MinionIdentity id = target != null ? target.GetComponent<MinionIdentity>() : null;
            if (id == null) { currentId = null; ClearCards(); return; }

            if (currentId == id && spawnedCards.Count == WhaleSkins.All.Count && spawnedCards.Count > 0)
            {
                UpdateCardStates();
                return;
            }
            currentId = id;
            ClearCards();

            int n = WhaleSkins.All.Count;
            int rows = Mathf.CeilToInt(n / 3f);
            ApplyPanelHeight(rows);
            Debug.Log("[WHALE] skin tab bind id=" + id.gameObject.name + " n=" + n + " bodyActive=" + (body != null && body.activeInHierarchy)
                + " bodyRect=" + (body != null ? body.GetComponent<RectTransform>().rect.ToString() : "null")
                + " gridRect=" + (gridRoot != null ? gridRoot.rect.ToString() : "null")
                + " parentRect=" + (body != null && body.transform.parent is RectTransform ? ((RectTransform)body.transform.parent).rect.ToString() : "null"));

            for (int i = 0; i < WhaleSkins.All.Count; i++)
            {
                WhaleSkins.Skin skin = WhaleSkins.All[i];
                string sid = skin.id;

                GameObject card = Util.KInstantiateUI(cardPrefab, gridRoot.gameObject, true);
                card.name = "SkinCard_" + sid;
                spawnedCards.Add(card);

                HierarchyReferences chr = card.GetComponent<HierarchyReferences>();
                if (chr != null)
                {
                    Image fg = chr.TryGetReference<Image>("FGImage");
                    if (fg != null)
                    {
                        fg.sprite = GetIcon(sid);
                        fg.SetAlpha(1f);
                        fg.preserveAspect = true;
                        fg.type = Image.Type.Simple;
                        RectTransform frt = fg.rectTransform();
                        frt.anchorMin = new Vector2(0.08f, 0.24f);
                        frt.anchorMax = new Vector2(0.92f, 0.95f);
                        frt.offsetMin = Vector2.zero;
                        frt.offsetMax = Vector2.zero;
                    }
                    UIMannequin man = chr.TryGetReference<UIMannequin>("Mannequin");
                    if (man != null) man.gameObject.SetActive(false);
                    Image dlc = chr.TryGetReference<Image>("DlcBanner");
                    if (dlc != null) dlc.gameObject.SetActive(false);
                }

                if (labelTemplate != null)
                {
                    GameObject lgo = UnityEngine.Object.Instantiate(labelTemplate, card.transform, false);
                    lgo.name = "SkinName";
                    lgo.SetActive(true);
                    LocText lt = lgo.GetComponent<LocText>();
                    if (lt != null)
                    {
                        RectTransform lrt = lt.rectTransform();
                        lrt.anchorMin = new Vector2(0f, 0f);
                        lrt.anchorMax = new Vector2(1f, 0f);
                        lrt.pivot = new Vector2(0.5f, 0f);
                        lrt.anchoredPosition = new Vector2(0f, 4f);
                        lrt.sizeDelta = new Vector2(-8f, 26f);
                        lt.fontSize = 14f;
                        lt.alignment = TextAlignmentOptions.Center;
                        lt.SetText(skin.label);
                        lt.color = Color.white;
                    }
                }

                ToolTip tt = card.GetComponent<ToolTip>();
                if (tt != null) tt.SetSimpleTooltip(skin.label);

                MultiToggle mt = card.GetComponent<MultiToggle>();
                if (mt != null)
                {
                    mt.onClick = (System.Action)delegate
                    {
                        if (currentId == null) return;
                        WhaleSkins.Apply(currentId, sid);
                        UpdateCardStates();
                        try { if (RootMenu.Instance != null) RootMenu.Instance.Refresh(); } catch { }
                        Debug.Log("[WHALE] skin tab select id=" + sid + " on=" + currentId.gameObject.name);
                    };
                    cardToggles[sid] = mt;
                }
            }
            UpdateCardStates();
        }

        static void ClearCards()
        {
            for (int i = 0; i < spawnedCards.Count; i++)
                if (spawnedCards[i] != null) UnityEngine.Object.Destroy(spawnedCards[i]);
            spawnedCards.Clear();
            cardToggles.Clear();
        }

        static void UpdateCardStates()
        {
            if (currentId == null) return;
            string cur = WhaleSkins.GetAssignedId(currentId);
            foreach (var kv in cardToggles)
            {
                if (kv.Value == null) continue;
                kv.Value.ChangeState(kv.Key == cur ? 1 : 0, true);
            }
        }

        static void LoadPng(Texture2D tex, byte[] bytes)
        {
            // UnityEngine.ImageConversionModule 目标框架较新，不能直接静态引用；改用反射调用
            Type t = null;
            foreach (Assembly asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                if (!asm.GetName().Name.StartsWith("UnityEngine.ImageConversionModule", StringComparison.Ordinal)) continue;
                t = asm.GetType("UnityEngine.ImageConversion");
                if (t != null) break;
            }
            if (t == null) t = Type.GetType("UnityEngine.ImageConversion, UnityEngine.ImageConversionModule");
            if (t != null)
            {
                MethodInfo mi = t.GetMethod("LoadImage", BindingFlags.Static | BindingFlags.Public, null, new Type[] { typeof(Texture2D), typeof(byte[]) }, null);
                if (mi != null) { mi.Invoke(null, new object[] { tex, bytes }); return; }
            }
            MethodInfo old = typeof(Texture2D).GetMethod("LoadImage", BindingFlags.Instance | BindingFlags.Public, null, new Type[] { typeof(byte[]) }, null);
            if (old != null) { old.Invoke(tex, new object[] { bytes }); return; }
            throw new Exception("ImageConversion.LoadImage not available");
        }

        static Sprite GetIcon(string skinId)
        {
            Sprite sp;
            if (iconCache.TryGetValue(skinId, out sp) && sp != null) return sp;
            try
            {
                string file = skinId == "vanilla" ? "original" : (skinId == "whale" ? "deepseek" : skinId);
                string modDir = Path.GetDirectoryName(typeof(WhaleSkins).Assembly.Location);
                string p = Path.Combine(Path.Combine(modDir, "skin_icons"), file + ".png");
                if (File.Exists(p))
                {
                    Texture2D tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                    LoadPng(tex, File.ReadAllBytes(p));
                    tex.wrapMode = TextureWrapMode.Clamp;
                    tex.filterMode = FilterMode.Bilinear;
                    sp = Sprite.Create(tex, new Rect(0f, 0f, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
                }
                else
                {
                    sp = Assets.GetSprite("unknown");
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning("[WHALE] skin icon load failed " + skinId + ": " + e.Message);
                sp = Assets.GetSprite("unknown");
            }
            iconCache[skinId] = sp;
            return sp;
        }
    }
}