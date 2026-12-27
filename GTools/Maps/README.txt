Source 2 map import
==================

Inferno uses the official de_inferno.vpk from the locally installed CS2. Raw source exports remain under ArtSource/CS2Imports/Inferno (ignored by Git). Inferno and Dust II are archived. Routine builds and local servers use only Amber Souk and the firing range.

Tools: Source 2 Viewer CLI 20.1 or newer (compiled shader v72 support), Blender, Python with Pillow and NumPy, Unity 2022.3.47f1c1.
Upstream shader semantics: https://github.com/ValveResourceFormat/ValveResourceFormat/blob/master/Renderer/Shaders/complex.frag.slang

Historical Inferno import procedure (requires the archived source files and editor tools)
1. Export maps/de_inferno/world.vwrld_c from the local map VPK to ArtSource/CS2Imports/Inferno/de_inferno.gltf with --gltf_export_format gltf --gltf_export_materials --gltf_textures_adapt and the local csgo/gameinfo.gi.
2. Decompile maps/de_inferno/entities/default_ents.vents_c from that VPK into ArtSource/CS2Imports/Inferno/entities.txt. The standard-map disabled state is essential: the world export also contains inactive 2v2 barricades and props.
3. Run Blender in background with GTools/Maps/export_geometry.py -- --source ArtSource/CS2Imports/Inferno --map Inferno.
4. Run GTools/DustII/restore_alpha.py --source ArtSource/CS2Imports/Inferno --gltf de_inferno.gltf --archive <csgo/pak01_dir.vpk> --exporter <Source2Viewer-CLI.exe> --output .build-check/inferno-alpha.
5. Run GTools/Maps/prepare_import.py --map Inferno. This creates an isolated .build-check/inferno-import project, including the overlay shader and material/source-state manifest. It preserves full texture resolution and original geometry.
6. In that isolated project, run Unity Edit Mode executeMethod BuildImportedMap.Run --import-map Inferno. It checks mesh count, triangle count, scale, source-disabled prop identity, material bindings, texture resolution and collision rays before writing the prefab/scene. FBX material names with Blender suffixes (such as .001) are rebound by their preserved source material index; embedded fallback materials must not survive into the map prefab.
7. Copy the generated Assets/Art/Maps/Inferno assets WITH their .meta files and Inferno.unity to a full isolated project. Restore DemolitionLayout.json, the Inferno map definition and the archived editor tools first. Run OperationBlacktide.EditorTools.BuildMapContent.Inferno to author training/battle/server scenes, spawn pools, navigation, tactical routes, radar and the lobby map picker. Scene generation verifies matching client/server colliders and connected walkable spawns/sites.
8. Publish the resulting map assets, scenes, radar, UI prefab and build settings together. Do not publish an import whose generation/checks failed. No Play Mode or runtime regression is part of this workflow.

Map choice
----------
MapCatalog is shared by the client and servers. A one-map pool is fixed; a multi-map pool is sampled once. Multiplayer clients load the server assignment. Queue packing requires a nonempty intersection of all party map pools. Room creation saves the host's pool; toggling AI does not replace it. Reconnect retains the original map. Battle tickets and welcome packets bind the selected map.

Amber Souk is the default map. The local launcher starts one authoritative arena per map in MapCatalog order.

  AmberSouk    amber-souk-v1     base       UDP 7778
  FiringRange  firing-range-v1   base + 1   UDP 7779

Each managed arena records its map ID and port alongside its process identity. Restart managed servers after rebuilding the client and servers together. Demolition allocates one process per match using its manifest MapId. A manually launched Amber Souk battle host uses --map amber-souk-v1 --port 7778 by default.

Amber Souk
----------
琥珀集市 (amber-souk-v1) is an original Blender environment with a shared ground plane. The AmberSouk/ folder contains the authored geometry, layout generator, static audit and rebuild notes. See AmberSouk/README.md.

Test firing range
----------------
The map named 测试-靶场 (firing-range-v1) is an 80 x 80 metre flat floor with five target boards. All geometry uses Unity primitives; there are no imported models or textures. Ground, boards, stands and bases have colliders. In training, the boards reuse TrainingTarget damage, hit flash and three-second reset; no extra character targets are spawned. In multiplayer, the boards remain static map geometry so the client and server keep identical collision.

Use OperationBlacktide/Maps/Generate test firing range (OperationBlacktide.EditorTools.BuildFiringRange.Build in batch Edit Mode) to rebuild its prefab, materials, lobby preview, training/arena/server scenes, navigation and radar. The tactical spawn/site layout is Assets/Art/Maps/FiringRange/DemolitionLayout.json. This authoring command does not enter Play Mode or launch clients. Map selection permits one fixed map or a random choice among the selected maps.
