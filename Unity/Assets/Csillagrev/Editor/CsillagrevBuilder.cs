using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Csillagrev.EditorTools
{
    /// <summary>
    /// A teljes játék kódból felépítve: projektbeállítás → anyagok → jelenet → WebGL.
    /// Menü: Csillagrév/…  ·  Batch: -executeMethod Csillagrev.EditorTools.CsillagrevBuilder.BatchAll
    /// A jelenetet a Blender-FBX elnevezései vezérlik (_Walls, _Roof, _Solid, _NC, _INV, _Hay, _Spin, MK_*).
    /// </summary>
    public static class CsillagrevBuilder
    {
        const string Root = "Assets/Csillagrev";
        const string ScenePath = Root + "/Scenes/Csillagrev.unity";
        const string TownFbx = Root + "/Models/Csillagrev_Varos.fbx";
        const string CharFbx = Root + "/Models/Lampagyujto.fbx";

        [Serializable] class MatItem { public string name; public float[] color; public string texture; public float smoothness; public float metallic; public float[] emission; }
        [Serializable] class MatList { public MatItem[] items; }

        // ------------------------------------------------------------ belépési pontok
        public static void BatchAll()
        {
            try
            {
                SetupProject();
                CreateMaterials();
                BuildScene();
                bool ok = BuildWebGL();
                EditorApplication.Exit(ok ? 0 : 2);
            }
            catch (Exception e)
            {
                Debug.LogError("[Csillagrev] HIBA: " + e);
                EditorApplication.Exit(1);
            }
        }

        public static void BatchSceneOnly()
        {
            try { SetupProject(); CreateMaterials(); BuildScene(); EditorApplication.Exit(0); }
            catch (Exception e) { Debug.LogError("[Csillagrev] HIBA: " + e); EditorApplication.Exit(1); }
        }

        [MenuItem("Csillagrév/Minden (beállítás + anyagok + jelenet)")]
        public static void MenuAll() { SetupProject(); CreateMaterials(); BuildScene(); }
        [MenuItem("Csillagrév/WebGL build")]
        public static void MenuBuild() { BuildWebGL(); }

        // ------------------------------------------------------------ 1. projekt
        public static void SetupProject()
        {
            // rétegek
            var tm = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            var layers = tm.FindProperty("layers");
            layers.GetArrayElementAtIndex(8).stringValue = "Climbable";
            layers.GetArrayElementAtIndex(9).stringValue = "Player";
            layers.GetArrayElementAtIndex(10).stringValue = "NoCamera";
            tm.ApplyModifiedPropertiesWithoutUndo();

            PlayerSettings.companyName = "Csillagrev Demo";
            PlayerSettings.productName = "Csillagrév – A lámpagyújtó";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.runInBackground = true;
            PlayerSettings.bakeCollisionMeshes = true;
            PlayerSettings.SplashScreen.show = false;
            // nincs telemetria a demóban
            UnityEditor.Analytics.AnalyticsSettings.enabled = false;
            UnityEditor.Analytics.PerformanceReportingSettings.enabled = false;
            UnityEditor.CrashReporting.CrashReportingSettings.enabled = false;
            PlayerSettings.defaultWebScreenWidth = 1280;
            PlayerSettings.defaultWebScreenHeight = 720;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.WebGL, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.WebGL, new[] { GraphicsDeviceType.OpenGLES3 });
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
            PlayerSettings.WebGL.decompressionFallback = true;
            PlayerSettings.WebGL.dataCaching = true;
            PlayerSettings.WebGL.template = "PROJECT:Csillagrev";
            PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly;
            PlayerSettings.WebGL.nameFilesAsHashes = false;

            var pc = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/PC_RPAsset.asset");
            if (pc != null)
            {
                GraphicsSettings.defaultRenderPipeline = pc;
                for (int i = 0; i < QualitySettings.names.Length; i++)
                {
                    QualitySettings.SetQualityLevel(i, false);
                    QualitySettings.renderPipeline = pc;
                }
                QualitySettings.SetQualityLevel(QualitySettings.names.Length - 1, false);
            }
            AssetDatabase.SaveAssets();
            Debug.Log("[Csillagrev] projektbeállítás kész");
        }

        // ------------------------------------------------------------ 2. anyagok
        public static void CreateMaterials()
        {
            AssetDatabase.Refresh();
            Directory.CreateDirectory(Root + "/Materials");
            var list = JsonUtility.FromJson<MatList>(File.ReadAllText(Root + "/Models/materials.json"));
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            // ezek futásidőben kapnak fényt → az _EMISSION kulcsszó kell a buildbe
            var emissive = new HashSet<string> { "M_WindowGlass", "M_BeaconGlass", "M_LampGlass", "M_PlayerLanternGlass", "M_Coals", "M_Shard" };
            foreach (var it in list.items)
            {
                string path = $"{Root}/Materials/{it.name}.mat";
                var m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (m == null) { m = new Material(lit); AssetDatabase.CreateAsset(m, path); }
                m.shader = lit;
                var col = new Color(it.color[0], it.color[1], it.color[2], 1f);
                m.SetColor("_BaseColor", col);
                m.SetFloat("_Smoothness", it.smoothness);
                m.SetFloat("_Metallic", it.metallic);
                if (!string.IsNullOrEmpty(it.texture))
                {
                    var tex = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/Textures/T_{it.texture}.png");
                    var nrm = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/Textures/T_{it.texture}_N.png");
                    m.SetTexture("_BaseMap", tex);
                    if (nrm) { m.SetTexture("_BumpMap", nrm); m.SetFloat("_BumpScale", 0.8f); m.EnableKeyword("_NORMALMAP"); }
                }
                else
                {
                    m.SetTexture("_BaseMap", null);
                    m.SetTexture("_BumpMap", null);
                    m.DisableKeyword("_NORMALMAP");
                }
                bool emit = emissive.Contains(it.name) || (it.emission != null && it.emission.Length == 4);
                if (emit)
                {
                    m.EnableKeyword("_EMISSION");
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                    Color e = Color.black;
                    if (it.emission != null && it.emission.Length == 4)
                        e = new Color(it.emission[0], it.emission[1], it.emission[2]) * it.emission[3];
                    m.SetColor("_EmissionColor", e);
                }
                else m.DisableKeyword("_EMISSION");
                EditorUtility.SetDirty(m);
            }
            // csillagok és égbolt
            var stars = LoadOrCreate($"{Root}/Materials/M_Stars.mat", Shader.Find("Csillagrev/Stars"));
            stars.SetFloat("_Intensity", 1f);
            var sky = LoadOrCreate($"{Root}/Materials/M_Sky.mat", Shader.Find("Skybox/Procedural"));
            sky.SetFloat("_SunDisk", 2f);
            sky.SetFloat("_SunSize", 0.05f);
            sky.SetFloat("_SunSizeConvergence", 4f);
            sky.SetFloat("_AtmosphereThickness", 1.35f);
            sky.SetColor("_SkyTint", new Color(0.55f, 0.5f, 0.6f));
            sky.SetColor("_GroundColor", new Color(0.42f, 0.36f, 0.36f));
            sky.SetFloat("_Exposure", 1.25f);
            AssetDatabase.SaveAssets();

            foreach (var fbx in new[] { TownFbx, CharFbx }) RemapModel(fbx);
            Debug.Log("[Csillagrev] anyagok kész: " + list.items.Length);
        }

        static Material LoadOrCreate(string path, Shader shader)
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(shader); AssetDatabase.CreateAsset(m, path); }
            m.shader = shader;
            EditorUtility.SetDirty(m);
            return m;
        }

        static void RemapModel(string path)
        {
            var mi = (ModelImporter)AssetImporter.GetAtPath(path);
            if (mi == null) throw new Exception("Nincs modell: " + path);
            int n = 0;
            foreach (var mat in AssetDatabase.LoadAllAssetsAtPath(path).OfType<Material>())
            {
                var target = AssetDatabase.LoadAssetAtPath<Material>($"{Root}/Materials/{mat.name}.mat");
                if (target == null) { Debug.LogWarning("[Csillagrev] ismeretlen anyag: " + mat.name); continue; }
                mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), mat.name), target);
                n++;
            }
            mi.SaveAndReimport();
            int mapped = mi.GetExternalObjectMap().Count(kv => kv.Key.type == typeof(Material));
            Debug.Log($"[Csillagrev] {Path.GetFileName(path)}: {n} új, összesen {mapped} anyag bekötve");
        }

        // ------------------------------------------------------------ 3. jelenet
        public static void BuildScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            int climb = LayerMask.NameToLayer("Climbable");
            int playerLayer = LayerMask.NameToLayer("Player");
            int noCam = LayerMask.NameToLayer("NoCamera");

            // --- város
            var town = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(TownFbx));
            PrefabUtility.UnpackPrefabInstance(town, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            town.name = "Csillagrev";
            town.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            OrientTown(town.transform);

            Transform spawn = null, tower = null, bellPivot = null;
            var all = town.GetComponentsInChildren<Transform>(true);
            int colliders = 0;
            foreach (var t in all)
            {
                string n = t.name;
                var mf = t.GetComponent<MeshFilter>();
                var mr = t.GetComponent<MeshRenderer>();
                bool dynamicBranch = IsDynamic(t);
                if (mf && mr)
                {
                    if (n.EndsWith("_INV"))
                    {
                        AddCollider(t, mf); colliders++;
                        UnityEngine.Object.DestroyImmediate(mr);
                        t.gameObject.layer = n.Contains("Ramp") ? 0 : noCam;
                    }
                    else if (n.EndsWith("_Hay"))
                    {
                        var hc = t.parent.gameObject.AddComponent<HayCart>();
                        hc.bounds = mr.bounds;
                        mr.shadowCastingMode = ShadowCastingMode.On;
                    }
                    else if (!n.EndsWith("_NC"))
                    {
                        AddCollider(t, mf); colliders++;
                        if (n.EndsWith("_Walls")) t.gameObject.layer = climb;
                    }
                    if (n.StartsWith("Hegyek") || n.StartsWith("Folyo") || n.StartsWith("Kut_Viz"))
                        mr.shadowCastingMode = ShadowCastingMode.Off;
                    if (n.StartsWith("Terep")) mr.shadowCastingMode = ShadowCastingMode.Off;
                    if (!dynamicBranch)
                        GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.BatchingStatic);
                }

                if (n.StartsWith("MK_Lantern_"))
                {
                    var l = t.gameObject.AddComponent<Lantern>();
                    l.Index = int.Parse(n.Substring("MK_Lantern_".Length));
                    l.radius = 2.6f;
                }
                else if (n.StartsWith("MK_Shard_")) t.gameObject.AddComponent<StarShard>();
                else if (n == "MK_Forge") { var f = t.gameObject.AddComponent<ForgeFire>(); f.radius = 3.5f; }
                else if (n == "MK_ForgeLight") AddFire(t, 3.0f, 10f);
                else if (n == "MK_FireLight") AddFire(t, 2.2f, 8f);
                else if (n == "MK_Bell") bellPivot = t;
                else if (n == "MK_Viewpoint") { var v = t.gameObject.AddComponent<Viewpoint>(); v.radius = 2.4f; }
                else if (n == "MK_Spawn") spawn = t;
                else if (n == "B_Harangtorony") tower = t;
                else if (n.EndsWith("_Spin")) t.gameObject.AddComponent<Spinner>();
            }
            foreach (var t in all)
                if (t.name == "MK_BellUse")
                {
                    var b = t.gameObject.AddComponent<BellRinger>();
                    b.bell = bellPivot;
                    b.radius = 2.8f;
                }
            Debug.Log($"[Csillagrev] város: {all.Length} objektum, {colliders} ütköző");

            // --- nap, égbolt
            var sunGo = new GameObject("Nap");
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.85f;
            sun.intensity = 1.3f;
            sunGo.transform.rotation = Quaternion.Euler(14f, 248f, 0);
            var skyMat = AssetDatabase.LoadAssetAtPath<Material>($"{Root}/Materials/M_Sky.mat");
            RenderSettings.skybox = skyMat;
            RenderSettings.sun = sun;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = 70f;
            RenderSettings.fogEndDistance = 520f;
            RenderSettings.fogColor = new Color(0.8f, 0.6f, 0.52f);

            // --- utófeldolgozás
            var volGo = new GameObject("Utofeldolgozas");
            var vol = volGo.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.sharedProfile = CreateVolumeProfile();

            // --- játékos
            var player = new GameObject("Jatekos");
            Vector3 spawnPos = spawn ? spawn.position : new Vector3(0, 0.2f, -10f);
            player.transform.position = spawnPos;
            var cc = player.AddComponent<CharacterController>();
            cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0, 0.92f, 0);
            cc.slopeLimit = 50f; cc.stepOffset = 0.38f; cc.skinWidth = 0.04f; cc.minMoveDistance = 0f;
            var model = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(CharFbx));
            PrefabUtility.UnpackPrefabInstance(model, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            model.name = "Modell";
            model.transform.SetParent(player.transform, false);
            model.transform.localPosition = Vector3.zero;
            // függőleges tengely: a fej a talppont fölött van (az importer tengelyátváltásától függetlenül)
            var headT = model.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "Head");
            if (headT)
            {
                Vector3 upNow = (headT.position - model.transform.position).normalized;
                model.transform.rotation = Quaternion.FromToRotation(upNow, Vector3.up) * model.transform.rotation;
            }
            var front = model.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "MK_Front");
            if (front)
            {
                Vector3 d = Vector3.ProjectOnPlane(front.position - model.transform.position, Vector3.up);
                if (d.sqrMagnitude > 1e-4f)
                    model.transform.rotation = Quaternion.FromToRotation(d.normalized, Vector3.forward) * model.transform.rotation;
                Debug.Log($"[Csillagrev] szereplő eleje: {d.normalized} → igazítva");
            }
            var bounds = new Bounds(player.transform.position, Vector3.zero);
            foreach (var r in model.GetComponentsInChildren<Renderer>()) { bounds.Encapsulate(r.bounds); r.shadowCastingMode = ShadowCastingMode.On; }
            Debug.Log($"[Csillagrev] szereplő mérete: {bounds.size}");
            SetLayerRecursive(player, playerLayer);
            var handLamp = model.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "HandLamp");
            var lampGo = new GameObject("LampasFeny");
            lampGo.transform.SetParent(handLamp ? handLamp : player.transform, false);
            lampGo.transform.position = (handLamp ? handLamp.position : player.transform.position + Vector3.up) + Vector3.down * 0.2f;
            var lampLight = lampGo.AddComponent<Light>();
            lampLight.type = LightType.Point;
            lampLight.color = new Color(1f, 0.66f, 0.32f);
            lampLight.range = 6.5f;
            lampLight.intensity = 1.8f;
            lampLight.shadows = LightShadows.None;
            lampGo.AddComponent<FlickerLight>().baseIntensity = 1.8f;
            lampGo.GetComponent<FlickerLight>().amount = 0.35f;

            var pcComp = player.AddComponent<PlayerController>();
            pcComp.lampLight = lampLight;
            pcComp.climbMask = 1 << climb;
            pcComp.solidMask = (1 << 0) | (1 << noCam);
            var anim = player.AddComponent<PlayerAnimator>();
            anim.model = model.transform;

            if (tower)
            {
                Vector3 to = Vector3.ProjectOnPlane(tower.position - spawnPos, Vector3.up);
                player.transform.rotation = Quaternion.LookRotation(to.normalized, Vector3.up);
            }

            // --- kamera
            var camGo = new GameObject("Kamera");
            camGo.tag = "MainCamera";
            var cam = camGo.AddComponent<Camera>();
            cam.nearClipPlane = 0.12f;
            cam.farClipPlane = 1500f;
            cam.fieldOfView = 60f;
            camGo.AddComponent<AudioListener>();
            camGo.AddComponent<CameraShake>();
            var urpCam = cam.GetUniversalAdditionalCameraData();
            urpCam.renderPostProcessing = true;
            urpCam.antialiasing = AntialiasingMode.FastApproximateAntialiasing;
            var tpc = camGo.AddComponent<ThirdPersonCamera>();
            tpc.target = pcComp;
            tpc.introFocus = tower;
            tpc.collisionMask = (1 << 0) | (1 << climb);
            camGo.transform.position = spawnPos + new Vector3(0, 30, -40);
            pcComp.cameraTransform = camGo.transform;

            // --- csillagok
            var starGo = new GameObject("Csillagok", typeof(MeshFilter), typeof(MeshRenderer));
            var sf = starGo.AddComponent<StarField>();
            sf.material = AssetDatabase.LoadAssetAtPath<Material>($"{Root}/Materials/M_Stars.mat");

            // --- vezérlők
            var gmGo = new GameObject("Jatek");
            var sky = gmGo.AddComponent<SkyController>();
            sky.sun = sun;
            sky.skyboxTemplate = skyMat;
            sky.windowGlass = AssetDatabase.LoadAssetAtPath<Material>($"{Root}/Materials/M_WindowGlass.mat");
            sky.streetLampGlass = AssetDatabase.LoadAssetAtPath<Material>($"{Root}/Materials/M_LampGlass.mat");
            sky.stars = sf;
            var audio = gmGo.AddComponent<GameAudio>();
            string A(string f) => $"{Root}/Audio/{f}.wav";
            AudioClip Clip(string f) => AssetDatabase.LoadAssetAtPath<AudioClip>(A(f));
            audio.steps = new[] { Clip("lepes_1"), Clip("lepes_2"), Clip("lepes_3"), Clip("lepes_4") };
            audio.jump = Clip("ugras"); audio.land = Clip("erkezes"); audio.grab = Clip("kapaszkodas");
            audio.ignite = Clip("gyujtas"); audio.bell = Clip("harang"); audio.shard = Clip("szilank");
            audio.hay = Clip("szena"); audio.viewpoint = Clip("kilato"); audio.click = Clip("kattintas");
            audio.ambience = Clip("alkony_hatter"); audio.music = Clip("zene_alkony");
            var ui = gmGo.AddComponent<GameUI>();
            ui.serif = AssetDatabase.LoadAssetAtPath<Font>($"{Root}/Fonts/NotoSerif-SemiBold.ttf");
            ui.serifItalic = AssetDatabase.LoadAssetAtPath<Font>($"{Root}/Fonts/NotoSerif-Italic.ttf");
            ui.sans = AssetDatabase.LoadAssetAtPath<Font>($"{Root}/Fonts/Inter-Medium.ttf");
            ui.sansBold = AssetDatabase.LoadAssetAtPath<Font>($"{Root}/Fonts/Inter-SemiBold.ttf");
            ui.cam = cam;
            var gm = gmGo.AddComponent<GameManager>();
            gm.player = pcComp; gm.cam = tpc; gm.sky = sky; gm.ui = ui;

            Directory.CreateDirectory(Root + "/Scenes");
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("[Csillagrev] jelenet mentve: " + ScenePath);
        }

        /// <summary>
        /// A város tájolása ismert pontokból: a kilátópont pontosan a torony alappontja
        /// fölött van (→ „fel”), a torony a város középpontjától északra (→ +Z).
        /// Így nem számít, hogyan értelmezi az FBX-importer a tengelyeket.
        /// </summary>
        static void OrientTown(Transform town)
        {
            var ts = town.GetComponentsInChildren<Transform>(true);
            var towerT = ts.FirstOrDefault(x => x.name == "B_Harangtorony");
            var view = ts.FirstOrDefault(x => x.name == "MK_Viewpoint");
            if (!towerT || !view) throw new Exception("Hiányzó tájolási pont (B_Harangtorony / MK_Viewpoint)");
            Vector3 upNow = (view.position - towerT.position).normalized;
            town.rotation = Quaternion.FromToRotation(upNow, Vector3.up) * town.rotation;
            Vector3 north = Vector3.ProjectOnPlane(towerT.position - town.position, Vector3.up);
            if (north.sqrMagnitude > 1e-4f)
                town.rotation = Quaternion.FromToRotation(north.normalized, Vector3.forward) * town.rotation;
            Debug.Log($"[Csillagrev] város tájolva: torony {towerT.position}, kilátópont {view.position}");
        }

        static bool IsDynamic(Transform t)
        {
            for (var p = t; p != null; p = p.parent)
                if (p.name.StartsWith("MK_") || p.name.EndsWith("_Spin")) return true;
            return false;
        }

        static void AddCollider(Transform t, MeshFilter mf)
        {
            var mc = t.gameObject.AddComponent<MeshCollider>();
            mc.sharedMesh = mf.sharedMesh;
        }

        static void AddFire(Transform t, float intensity, float range)
        {
            var l = t.gameObject.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = new Color(1f, 0.5f, 0.18f);
            l.range = range;
            l.intensity = intensity;
            l.shadows = LightShadows.None;
            var f = t.gameObject.AddComponent<FlickerLight>();
            f.baseIntensity = intensity;
        }

        static void SetLayerRecursive(GameObject go, int layer)
        {
            go.layer = layer;
            foreach (Transform c in go.transform) SetLayerRecursive(c.gameObject, layer);
        }

        static VolumeProfile CreateVolumeProfile()
        {
            string path = $"{Root}/Settings/Csillagrev_Utofeldolgozas.asset";
            AssetDatabase.DeleteAsset(path);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);
            var bloom = profile.Add<Bloom>(true);
            bloom.threshold.Override(0.95f);
            bloom.intensity.Override(0.85f);
            bloom.scatter.Override(0.68f);
            var tone = profile.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.ACES);
            var ca = profile.Add<ColorAdjustments>(true);
            ca.postExposure.Override(0.35f);
            ca.contrast.Override(10f);
            ca.saturation.Override(8f);
            var vig = profile.Add<Vignette>(true);
            vig.intensity.Override(0.27f);
            vig.smoothness.Override(0.45f);
            foreach (var c in profile.components) { c.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy; AssetDatabase.AddObjectToAsset(c, profile); }
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        // ------------------------------------------------------------ 4. WebGL
        public static bool BuildWebGL()
        {
            // ideiglenes mappába épít, és csak siker után cseréli le a futó buildet
            string finalDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "WebGL"));
            string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "Build", "uj", "WebGL"));
            if (Directory.Exists(outDir)) Directory.Delete(outDir, true);
            var opts = new BuildPlayerOptions
            {
                scenes = new[] { ScenePath },
                locationPathName = outDir,
                target = BuildTarget.WebGL,
                targetGroup = BuildTargetGroup.WebGL,
                options = BuildOptions.None,
            };
            var report = BuildPipeline.BuildPlayer(opts);
            var s = report.summary;
            Debug.Log($"[Csillagrev] WebGL build: {s.result}, {s.totalSize / (1024 * 1024)} MB, {s.totalTime}, hibák: {s.totalErrors}");
            if (s.result != BuildResult.Succeeded) return false;
            if (Directory.Exists(finalDir)) Directory.Delete(finalDir, true);
            Directory.Move(outDir, finalDir);
            return true;
        }
    }
}
