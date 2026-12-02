import json
import streamlit.components.v1 as components


def render_ecorche_3d_viewer(selected_regions: list, side_affected: str = "Right", patient_gender: str = "Male"):
    """
    Gender-Adaptive 3D Musculoskeletal Ecorche & Deep Joint Cutaway Viewer (Three.js WebGL):
    - Adapts anatomical proportions & contours dynamically for Male, Female, or Neutral/Other
    - Highlights selected body regions and affected side with pulsing orange anatomical glow
    - Switchable Full Body Ecorche, Deep Shoulder Cutaway, and Spine & Pelvis Cutaway
    - Translucent Skin Shell toggle, Front/Back/Left/Right camera presets, zoom, and numbered pain pins
    """
    active_json = json.dumps(selected_regions or [])
    side_json = json.dumps(side_affected or "Right")
    gender_norm = str(patient_gender or "Male").strip()
    gender_json = json.dumps(gender_norm)

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        body {{
          margin: 0; background: #0F172A;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
          color: #F8FAFC;
        }}
        #wrap {{
          position: relative; width: 100%; height: 550px;
          border-radius: 12px; overflow: hidden; border: 1px solid #CBD5E1;
          background: radial-gradient(circle at 50% 38%, #26334D 0%, #0F172A 100%);
        }}
        .top-hud {{
          position: absolute; top: 10px; left: 10px; right: 10px;
          display: flex; justify-content: space-between; align-items: center;
          gap: 6px; z-index: 20; flex-wrap: wrap;
        }}
        .btn-row {{ display: flex; gap: 5px; flex-wrap: wrap; align-items: center; }}
        .vbtn {{
          background: rgba(27, 54, 93, 0.95); color: #F8FAFC;
          border: 1px solid #64748B; padding: 5px 9px; border-radius: 6px;
          font-size: 11px; font-weight: 600; cursor: pointer;
        }}
        .vbtn:hover {{ background: #F47920; border-color: #F47920; }}
        .vbtn.active {{ background: #F47920; border-color: #FDBA74; }}
        .vbtn.clear {{ background: rgba(153, 27, 27, 0.92); border-color: #DC2626; }}
        #badge {{
          background: #F47920; color: #FFFFFF;
          padding: 5px 11px; border-radius: 999px; font-size: 11px; font-weight: 700;
        }}
        .bottom-hud {{
          position: absolute; bottom: 10px; left: 10px; right: 10px;
          background: rgba(15, 23, 42, 0.92); border: 1px solid #334155;
          border-radius: 8px; padding: 7px 12px; font-size: 11px; color: #E2E8F0;
          display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap;
        }}
        #pin-readout {{ color: #FDBA74; font-weight: 600; }}
      </style>
    </head>
    <body>
      <div id="wrap">
        <div class="top-hud">
          <div class="btn-row">
            <button id="mode-full" class="vbtn active" onclick="setMode('full')">Full Ecorche ({gender_norm})</button>
            <button id="mode-shoulder" class="vbtn" onclick="setMode('shoulder')">Shoulder Cutaway</button>
            <button id="mode-spine" class="vbtn" onclick="setMode('spine')">Spine & Pelvis</button>
            <button id="btn-skin" class="vbtn" onclick="toggleSkin()">Skin Shell: ON</button>
            <button class="vbtn" onclick="setAngle(0)">Front</button>
            <button class="vbtn" onclick="setAngle(Math.PI)">Back</button>
            <button class="vbtn" onclick="setAngle(Math.PI/2)">Left</button>
            <button class="vbtn" onclick="setAngle(-Math.PI/2)">Right</button>
            <button class="vbtn clear" onclick="clearPins()">Clear Pins</button>
          </div>
          <span id="badge">{gender_norm} 3D Ecorche • Click muscle to drop pain pin</span>
        </div>
        <div class="bottom-hud">
          <span>Drag 360° • Scroll zoom • Auto-adapted to patient gender ({gender_norm}) • Click to pin pain</span>
          <span id="pin-readout">Pain pins: 0</span>
        </div>
      </div>

      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
      <script>
        const activeRegions = new Set({active_json});
        const sideFilter = {side_json};
        const patientGender = {gender_json};
        const isFemale = patientGender.toLowerCase() === "female";

        const container = document.getElementById('wrap');
        const badgeEl = document.getElementById('badge');
        const pinReadoutEl = document.getElementById('pin-readout');

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(36, container.clientWidth / container.clientHeight, 0.05, 100);
        camera.position.set(0, 0.96, 3.22);

        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
        renderer.setSize(container.clientWidth, container.clientHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        renderer.outputEncoding = THREE.sRGBEncoding;
        container.appendChild(renderer.domElement);

        scene.add(new THREE.AmbientLight(0xF8FAFC, 0.72));
        const keyLight = new THREE.DirectionalLight(0xFFF7ED, 0.98);
        keyLight.position.set(2.5, 4.2, 3.5);
        scene.add(keyLight);
        const rimLight = new THREE.DirectionalLight(0x93C5FD, 0.58);
        rimLight.position.set(-2.5, 2.5, -3.5);
        scene.add(rimLight);

        const gridHelper = new THREE.PolarGridHelper(0.64, 16, 4, 48, 0x64748B, 0x334155);
        scene.add(gridHelper);

        const rootGroup = new THREE.Group();
        scene.add(rootGroup);

        const fullBodyGroup = new THREE.Group();
        rootGroup.add(fullBodyGroup);

        const shoulderDetailGroup = new THREE.Group();
        shoulderDetailGroup.visible = false;
        rootGroup.add(shoulderDetailGroup);

        const spineDetailGroup = new THREE.Group();
        spineDetailGroup.visible = false;
        rootGroup.add(spineDetailGroup);

        const skinShellGroup = new THREE.Group();
        fullBodyGroup.add(skinShellGroup);

        const painPinsGroup = new THREE.Group();
        rootGroup.add(painPinsGroup);

        const clickableFull = [];
        const clickableShoulder = [];
        const clickableSpine = [];
        const highlightedMeshes = [];
        const markedPins = [];
        let currentMode = 'full';
        let skinVisible = true;

        function makeMat(hex, rough=0.42, metal=0.05, opacity=1.0, isSelected=false) {{
          return new THREE.MeshStandardMaterial({{
            color: hex,
            roughness: rough,
            metalness: metal,
            transparent: opacity < 1.0,
            opacity: opacity,
            emissive: isSelected ? 0xF47920 : 0x000000,
            emissiveIntensity: isSelected ? 0.45 : 0.0
          }});
        }}

        function sideMatches(s) {{
          if (sideFilter === "Bilateral" || sideFilter === "Central / Midline") return true;
          if (sideFilter === "Right" && s > 0) return true;
          if (sideFilter === "Left" && s < 0) return true;
          return s === 0;
        }}

        function addPart(group, clickList, geo, hex, x, y, z, rx=0, ry=0, rz=0, sx=1, sy=1, sz=1, region="", structure="", sideSign=0, rough=0.42, opacity=1.0) {{
          const isSel = region && activeRegions.has(region) && sideMatches(sideSign);
          const material = makeMat(hex, rough, 0.05, opacity, isSel);
          const mesh = new THREE.Mesh(geo, material);
          mesh.position.set(x, y, z);
          mesh.rotation.set(rx, ry, rz);
          mesh.scale.set(sx, sy, sz);
          mesh.userData = {{ region: region, structure: structure }};
          group.add(mesh);
          if (clickList) clickList.push(mesh);
          if (isSel) highlightedMeshes.push(mesh);
          return mesh;
        }}

        // Gender-adaptive anthropometric proportions
        const shoulderW = isFemale ? 0.172 : 0.198;
        const hipW = isFemale ? 0.092 : 0.078;
        const waistScale = isFemale ? 0.84 : 1.0;
        const muscleBulk = isFemale ? 0.88 : 1.02;

        // Head, Jaw & Neck
        addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.102, 24, 20), 0xC9A86A, 0, 1.66, 0, 0,0,0, 0.88, 1.12, 0.98, "TMJ / Jaw", "Temporalis / Cranium", 0);
        addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.074, 20, 16), 0xD9777F, 0, 1.56, 0.03, 0,0,0, 0.82, 0.80, 0.86, "TMJ / Jaw", "Masseter / TMJ Capsule", 0);
        addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(isFemale ? 0.042 : 0.049, isFemale ? 0.050 : 0.057, 0.14, 20), 0x6E8FB8, 0, 1.46, -0.01, 0,0,0, 1,1,1, "Cervical Spine (Neck)", "Cervical Paraspinal / SCM", 0);
        addPart(fullBodyGroup, clickableFull, new THREE.BoxGeometry(0.012, 0.28, 0.03), 0xF1EDE1, 0, 1.11, 0.078, 0,0,0, 1,1,1, "Lumbar Spine (Lower Back)", "Linea Alba", 0, 0.32);

        [-1, 1].forEach(s => {{
          // Pectoral & Anterior Chest
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.078 * muscleBulk, 20, 16), 0xD9777F, s*(isFemale ? 0.068 : 0.078), 1.33, 0.052, 0,0,-s*0.18, 1.12, 0.82, 0.56, "Thoracic Spine (Upper Back)", "Pectoralis Major", s);
          if (isFemale) {{
            // Anatomical anterior mammary glandular tissue overlay for female ecorche reference
            addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.052, 20, 16), 0xE2C478, s*0.064, 1.28, 0.082, 0.15, 0, 0, 0.95, 0.92, 0.82, "Thoracic Spine (Upper Back)", "Anterior Thoracic / Pectoral Fascia", s, 0.55);
          }}
          // Upper Back Trapezius & Rhomboids
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.085 * muscleBulk, 20, 16), 0xD9777F, s*0.076, 1.31, -0.056, 0,0,s*0.22, 1.12, 1.05, 0.54, "Thoracic Spine (Upper Back)", "Trapezius / Rhomboids", s);

          // Core & Lumbar
          [1.20, 1.12, 1.04, 0.96].forEach(yy => {{
            addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.036 * waistScale, 16, 14), 0xC85A68, s*0.038*waistScale, yy, 0.072, 0,0,0, 1.04, 0.88, 0.54, "Lumbar Spine (Lower Back)", "Rectus Abdominis", s);
          }});
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.048*waistScale, 0.056*waistScale, 0.24, 18), 0x7C73A8, s*0.104*waistScale, 1.10, 0.01, 0,0,-s*0.06, 0.72, 1.0, 1.12, "Lumbar Spine (Lower Back)", "External Oblique", s);
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.052, 0.062, 0.24, 18), 0x6E8FB8, s*0.062, 1.08, -0.054, 0,0,0, 1.0, 1.0, 0.74, "Lumbar Spine (Lower Back)", "Erector Spinae / Quadratus Lumborum", s);

          // Pelvis, Glutes & Hip
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(isFemale ? 0.094 : 0.086, 20, 18), 0xD47A6A, s*hipW, 0.88, -0.056, 0,0,0, 1.04, 1.06, 0.86, "Hip & Groin", "Gluteus Maximus / Piriformis", s);
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.066, 18, 16), 0x6E8FB8, s*(hipW + 0.015), 0.89, 0.042, 0,0,0, 0.95, 1.05, 0.75, "Hip & Groin", "Iliopsoas / TFL", s);

          // Upper Extremity
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.064 * muscleBulk, 20, 18), 0xC96A52, s*shoulderW, 1.35, 0.0, 0,0,-s*0.25, 0.95, 1.25, 0.95, "Shoulder Complex", "Deltoid / Rotator Cuff", s);
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.040*muscleBulk, 0.034*muscleBulk, 0.22, 18), 0xB86B84, s*(shoulderW + 0.04), 1.18, 0.012, 0,0,s*0.18, 1,1,1, "Shoulder Complex", "Biceps / Triceps Brachii", s);
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.034, 16, 14), 0xF1EDE1, s*(shoulderW + 0.07), 1.06, 0.0, 0,0,0, 1,1,1, "Elbow & Forearm", "Lateral/Medial Epicondyle", s, 0.32);
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.034*muscleBulk, 0.024*muscleBulk, 0.22, 18), 0x6BA38B, s*(shoulderW + 0.10), 0.94, 0.015, 0,0,s*0.14, 1,1,1, "Elbow & Forearm", "Forearm Extensors / Flexors", s);
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.030, 16, 14), 0xF1EDE1, s*(shoulderW + 0.13), 0.80, 0.025, 0,0,s*0.12, 0.65, 1.55, 0.95, "Wrist & Hand", "Carpal Tunnel / Wrist", s, 0.32);

          // Lower Extremity
          const legX = isFemale ? 0.098 : 0.095;
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.070*muscleBulk, 0.050*muscleBulk, 0.34, 20), 0x88B06A, s*legX, 0.66, 0.018, 0,0,-s*0.03, 0.95, 1.0, 1.05, "Hip & Groin", "Quadriceps Femoris", s);
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.046*muscleBulk, 0.035*muscleBulk, 0.32, 16), 0x6E8FB8, s*(legX - 0.036), 0.67, 0.0, 0,0,-s*0.05, 0.85, 1.0, 0.95, "Hip & Groin", "Hip Adductors", s);
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.062*muscleBulk, 0.046*muscleBulk, 0.33, 18), 0xB86B84, s*legX, 0.66, -0.025, 0,0,-s*0.03, 0.95, 1.0, 0.95, "Hip & Groin", "Hamstrings", s);
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.044, 18, 16), 0xF1EDE1, s*legX, 0.47, 0.015, 0,0,0, 0.95, 1.05, 1.0, "Knee Joint", "Patellofemoral / Meniscus", s, 0.32);
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.048*muscleBulk, 0.031*muscleBulk, 0.34, 20), 0x9E7BB5, s*legX, 0.27, -0.008, 0,0,0, 0.95, 1.0, 1.05, "Knee Joint", "Gastrocnemius / Tibialis Anterior", s);
          addPart(fullBodyGroup, clickableFull, new THREE.CylinderGeometry(0.015, 0.019, 0.14, 12), 0xF1EDE1, s*legX, 0.14, -0.028, 0,0,0, 1,1,1, "Ankle & Foot", "Achilles Tendon", s, 0.32);
          addPart(fullBodyGroup, clickableFull, new THREE.SphereGeometry(0.036, 16, 14), 0xF1EDE1, s*legX, 0.04, 0.038, 0,0,0, 0.88, 0.55, 1.85, "Ankle & Foot", "ATFL / Plantar Fascia", s, 0.32);
        }});

        const torsoSkin = new THREE.Mesh(
          new THREE.CylinderGeometry(isFemale ? 0.148 : 0.165, isFemale ? 0.162 : 0.145, 0.62, 24),
          makeMat(0xF5E6DC, 0.25, 0.0, 0.16, false)
        );
        torsoSkin.position.set(0, 1.12, 0);
        torsoSkin.scale.set(1.06, 1.0, 0.66);
        skinShellGroup.add(torsoSkin);

        // Shoulder Deep Cutaway
        addPart(shoulderDetailGroup, clickableShoulder, new THREE.CylinderGeometry(0.024, 0.028, 0.56, 18), 0xD6CBB5, 0.08, 1.42, 0.04, 0, 0, Math.PI/2 - 0.08, 1,1,1, "Shoulder Complex", "Clavicle / AC Joint", 0, 0.50);
        [1.26, 1.14, 1.02, 0.90, 0.78].forEach((ry, i) => {{
          const rib = new THREE.TorusGeometry(0.24 - i*0.01, 0.016, 12, 28, Math.PI * 0.85);
          addPart(shoulderDetailGroup, clickableShoulder, rib, 0xD6CBB5, 0.24, ry, -0.02, Math.PI/2, 0.2, -0.4, 1,1,1, "Thoracic Spine (Upper Back)", `Rib #${{i+2}}`, 0, 0.50);
        }});
        addPart(shoulderDetailGroup, clickableShoulder, new THREE.CylinderGeometry(0.036, 0.032, 0.68, 18), 0xD6CBB5, -0.14, 1.04, 0.0, 0, 0, 0.05, 1,1,1, "Shoulder Complex", "Humerus", 0, 0.50);
        addPart(shoulderDetailGroup, clickableShoulder, new THREE.SphereGeometry(0.135, 24, 20), 0xC96A52, -0.17, 1.26, 0.03, 0.1, 0.2, -0.22, 0.85, 1.55, 0.78, "Shoulder Complex", "Supraspinatus / Deltoid", 0);
        addPart(shoulderDetailGroup, clickableShoulder, new THREE.BoxGeometry(0.16, 0.34, 0.035), 0xD9777F, 0.06, 1.18, 0.11, -0.15, 0.2, 0.42, 1,1,1, "Shoulder Complex", "Pectoralis Minor", 0);
        addPart(shoulderDetailGroup, clickableShoulder, new THREE.CylinderGeometry(0.018, 0.026, 0.32, 16), 0xF1EDE1, -0.11, 1.16, 0.08, 0.08, 0, -0.14, 1,1,1, "Shoulder Complex", "Long Head Biceps Tendon", 0, 0.32);
        addPart(shoulderDetailGroup, clickableShoulder, new THREE.CylinderGeometry(0.034, 0.042, 0.38, 18), 0xB86B84, -0.13, 0.84, 0.08, 0, 0, 0.04, 1,1,1, "Shoulder Complex", "Biceps Belly", 0);

        // Spine & Pelvis Cutaway
        for (let v = 0; v < 12; v++) {{
          const vy = 0.88 + v * 0.058;
          const isLumbar = v < 5;
          const regName = isLumbar ? "Lumbar Spine (Lower Back)" : (v < 9 ? "Thoracic Spine (Upper Back)" : "Cervical Spine (Neck)");
          const lbl = isLumbar ? `L${{5 - v}} Vertebra` : (v < 9 ? `T${{13 - v}} Vertebra` : `C${{16 - v}} Vertebra`);
          addPart(spineDetailGroup, clickableSpine, new THREE.CylinderGeometry(0.052, 0.056, 0.038, 18), 0xE5DEC9, 0, vy, 0, 0,0,0, 1.1, 1.0, 0.9, regName, lbl, 0, 0.48);
          addPart(spineDetailGroup, clickableSpine, new THREE.CylinderGeometry(0.054, 0.054, 0.014, 18), 0x60A5FA, 0, vy - 0.026, 0, 0,0,0, 1.08, 1.0, 0.88, regName, `${{lbl}} Intervertebral Disc`, 0, 0.3);
        }}
        [-1, 1].forEach(s => {{
          addPart(spineDetailGroup, clickableSpine, new THREE.TorusGeometry(isFemale ? 0.155 : 0.135, 0.026, 12, 24, Math.PI * 0.9), 0xD6CBB5, s*(isFemale ? 0.12 : 0.105), 0.78, 0.02, 0.4, s*0.5, 0, 1,1,1, "Hip & Groin", "Iliac Crest / SI Joint", s, 0.5);
          addPart(spineDetailGroup, clickableSpine, new THREE.CylinderGeometry(0.022, 0.018, 0.36, 14), 0xC85A68, s*0.075, 1.06, -0.04, 0,0,0, 1,1,1, "Lumbar Spine (Lower Back)", "Multifidus / Erector Spinae", s);
        }});

        window.setMode = function(mode) {{
          currentMode = mode;
          fullBodyGroup.visible = (mode === 'full');
          shoulderDetailGroup.visible = (mode === 'shoulder');
          spineDetailGroup.visible = (mode === 'spine');
          document.getElementById('mode-full').classList.toggle('active', mode === 'full');
          document.getElementById('mode-shoulder').classList.toggle('active', mode === 'shoulder');
          document.getElementById('mode-spine').classList.toggle('active', mode === 'spine');
          const titles = {{
            full: `${{patientGender}} 3D Ecorche • Click muscle to drop pain pin`,
            shoulder: "Shoulder Deep Anatomy Cutaway",
            spine: "Spine, Discs & SI Joint Cutaway"
          }};
          badgeEl.textContent = titles[mode];
        }};

        window.toggleSkin = function() {{
          skinVisible = !skinVisible;
          skinShellGroup.visible = skinVisible;
          document.getElementById('btn-skin').textContent = skinVisible ? "Skin Shell: ON" : "Skin Shell: OFF";
        }};

        function dropPainPin(localPt, hitMesh) {{
          const num = markedPins.length + 1;
          const pinCore = new THREE.Mesh(
            new THREE.SphereGeometry(0.022, 16, 16),
            new THREE.MeshStandardMaterial({{ color: 0xEF4444, emissive: 0xB91C1C, roughness: 0.2 }})
          );
          pinCore.position.copy(localPt);
          const pinRing = new THREE.Mesh(
            new THREE.SphereGeometry(0.044, 16, 16),
            new THREE.MeshBasicMaterial({{ color: 0xF47920, transparent: true, opacity: 0.52 }})
          );
          pinRing.position.copy(localPt);
          painPinsGroup.add(pinCore);
          painPinsGroup.add(pinRing);

          const ud = hitMesh.userData || {{}};
          const lr = localPt.x < -0.025 ? "Left " : (localPt.x > 0.025 ? "Right " : "");
          const structure = ud.structure || ud.region || "Anatomical Point";
          const desc = `#${{num}} ${{lr}}${{structure}}`;
          markedPins.push(desc);
          badgeEl.textContent = "Pinned: " + desc;
          pinReadoutEl.textContent = "Pain pins (" + markedPins.length + "): " + markedPins.slice(-2).join(" | ");
        }}

        window.clearPins = function() {{
          while (painPinsGroup.children.length > 0) painPinsGroup.remove(painPinsGroup.children[0]);
          markedPins.length = 0;
          badgeEl.textContent = "Pain pins cleared";
          pinReadoutEl.textContent = "Pain pins: 0";
        }};

        window.setAngle = function(radY) {{
          rootGroup.rotation.y = radY;
          rootGroup.rotation.x = 0;
        }};

        let dragging = false, moved = false, prevX = 0, prevY = 0;
        renderer.domElement.addEventListener('pointerdown', e => {{ dragging = true; moved = false; prevX = e.clientX; prevY = e.clientY; }});
        window.addEventListener('pointerup', () => {{ dragging = false; }});
        renderer.domElement.addEventListener('wheel', e => {{
          e.preventDefault();
          camera.position.z = Math.max(1.6, Math.min(4.6, camera.position.z + e.deltaY * 0.002));
        }}, {{ passive: false }});

        const raycaster = new THREE.Raycaster();
        const pointer = new THREE.Vector2();
        renderer.domElement.addEventListener('pointermove', e => {{
          if (!dragging) return;
          const dx = e.clientX - prevX;
          const dy = e.clientY - prevY;
          if (Math.abs(dx) > 2 || Math.abs(dy) > 2) moved = true;
          rootGroup.rotation.y += dx * 0.012;
          rootGroup.rotation.x = Math.max(-0.4, Math.min(0.4, rootGroup.rotation.x + dy * 0.008));
          prevX = e.clientX; prevY = e.clientY;
        }});

        renderer.domElement.addEventListener('click', e => {{
          if (moved) return;
          const rect = renderer.domElement.getBoundingClientRect();
          pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
          pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
          raycaster.setFromCamera(pointer, camera);
          const targets = currentMode === 'full' ? clickableFull : (currentMode === 'shoulder' ? clickableShoulder : clickableSpine);
          const hits = raycaster.intersectObjects(targets, true);
          if (hits.length > 0) {{
            const localPt = rootGroup.worldToLocal(hits[0].point.clone());
            dropPainPin(localPt, hits[0].object);
          }}
        }});

        let t = 0;
        function animate() {{
          requestAnimationFrame(animate);
          t += 0.05;
          const pulse = 0.35 + 0.25 * Math.sin(t);
          highlightedMeshes.forEach(m => {{
            if (m.material) m.material.emissiveIntensity = pulse;
          }});
          renderer.render(scene, camera);
        }}
        animate();
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=564)

FILE: ai_assistant.py
import json
import os
import requests
import streamlit as st

try:
    from google import genai
except Exception:
    genai = None

EMBEDDED_GEMINI_API_KEY = ""


def get_gemini_api_key() -> str:
    try:
        s_val = st.secrets.get("GEMINI_API_KEY")
        if s_val and str(s_val).strip():
            return str(s_val).strip()
    except Exception:
        pass
    e_val = os.environ.get("GEMINI_API_KEY")
    if e_val and e_val.strip():
        return e_val.strip()
    if EMBEDDED_GEMINI_API_KEY and EMBEDDED_GEMINI_API_KEY.strip():
        return EMBEDDED_GEMINI_API_KEY.strip()
    return ""


def generate_clinical_insights(context_payload: dict, detailed_plan: bool = False) -> str:
    api_key = get_gemini_api_key()
    mode_instruction = (
        "Generate a structured, session-by-session rehabilitation protocol tailored to the patient's gender, "
        "regional ROM, MMT grade, special tests, SINSS irritability, prior baseline comparison (if Re-Assessment), "
        "and matched clinic protocol precedents. Include: (1) Clinical Hypothesis & Progress Delta, "
        "(2) Contraindications & Load Guardrails, (3) Phase 1 Pain Modulation & Mobility, "
        "(4) Phase 2 Strengthening & Motor Control (exact sets/reps), and (5) Outcome Scale Reassessment Targets."
        if detailed_plan
        else "Provide a concise 5-bullet clinical summary covering probable tissue driver, SINSS load tolerance, "
        "gender/comorbidity precautions, baseline-to-current progress (if re-assessment), and primary rehab focus."
    )

    prompt = (
        "You are a clinical physiotherapy decision-support assistant for Dr. Geetanjali's PhysioWorks.\n"
        "Frame all observations as clinical support for licensed physiotherapists (not a standalone medical diagnosis).\n"
        f"{mode_instruction}\n\n"
        f"Structured Clinical Payload:\n{json.dumps(context_payload, indent=2)}"
    )

    models = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]
    errors = []

    if api_key:
        if genai is not None:
            try:
                client = genai.Client(api_key=api_key)
                for m in models:
                    try:
                        resp = client.models.generate_content(model=m, contents=prompt)
                        txt = getattr(resp, "text", None)
                        if txt and txt.strip():
                            return txt.strip()
                    except Exception as ex:
                        errors.append(f"SDK[{m}]: {ex}")
            except Exception as ex:
                errors.append(f"SDK init: {ex}")

        for m in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            try:
                r = requests.post(
                    url,
                    params={"key": api_key},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=30,
                )
                if r.status_code == 200:
                    data = r.json()
                    cands = data.get("candidates") or []
                    if cands:
                        parts = (cands[0].get("content") or {}).get("parts") or []
                        joined = "".join(p.get("text", "") for p in parts if p.get("text"))
                        if joined.strip():
                            return joined.strip()
                else:
                    errors.append(f"REST[{m}] HTTP {r.status_code}")
            except Exception as ex:
                errors.append(f"REST[{m}]: {ex}")

    regions = ", ".join(context_payload.get("affected_regions") or ["General Musculoskeletal"])
    side = context_payload.get("side_affected", "Right")
    gender = context_payload.get("patient_gender", "Adult")
    visit_type = context_payload.get("assessment_type", "Initial Assessment")
    nprs_act = context_payload.get("nprs_activity", "N/A")
    irr = context_payload.get("irritability", "Moderate")
    stage = context_payload.get("condition_stage", "Subacute")
    comorb = context_payload.get("comorbidities", "None")
    err_summary = "; ".join(errors[-2:]) if errors else "No GEMINI_API_KEY configured"
    status_note = f"*(Structured Clinical Fallback — {err_summary})*"

    if not detailed_plan:
        return (
            f"{status_note}\n\n"
            f"- **Visit & Profile:** {visit_type} | {gender} | {regions} ({side})\n"
            f"- **SINSS Profile:** Activity NPRS {nprs_act}/10 | Irritability: {irr} | Stage: {stage}\n"
            f"- **Safety & Comorbidities:** {comorb}\n"
            f"- **Primary Rehab Focus:** Symptom modulation within pain limits, targeted joint/soft-tissue mobility, and progressive neuromuscular control."
        )

    return (
        f"{status_note}\n\n"
        f"### Structured Rehabilitation Protocol — {regions} ({side} | {gender})\n"
        f"1. **Precautions & SINSS Guardrails:** {visit_type} | Stage **{stage}**, Irritability **{irr}**, Comorbidities: **{comorb}**. Keep intra-session pain <= 3/10.\n"
        f"2. **Phase 1 — Symptom Relief & Mobility (Sessions 1-4):** Indicated electrotherapy/thermal modalities, gentle articular/myofascial release, and pain-free AROM/AAROM (2 sets x 8-10 reps).\n"
        f"3. **Phase 2 — Strength & Kinetic Control (Sessions 5-10):** Progressive isometric (10s holds) to isotonic/eccentric loading and proximal stability drills (3 sets x 10-12 reps).\n"
        f"4. **Outcome Reassessment:** Re-measure NPRS (Rest/Activity/Night), regional ROM degrees, Oxford MMT grade, and baseline functional outcome score."
    )

