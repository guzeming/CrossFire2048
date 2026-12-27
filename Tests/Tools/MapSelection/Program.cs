using OperationBlacktide.Server.Demolition;
using OperationBlacktide.Shared.Battle;
using OperationBlacktide.Shared.Modes.Demolition;
using OperationBlacktide.Shared.Protocol;
using System.Security.Cryptography;

int checks = 0;
void Check(bool ok, string name) { checks++; if (!ok) throw new Exception(name); }
string[] all = { MapCatalog.AmberSouk, MapCatalog.FiringRange };
string[] previous = { MapCatalog.AmberSouk, MapCatalog.Inferno, MapCatalog.FiringRange };
string[] legacy = { MapCatalog.DustII, MapCatalog.Inferno, MapCatalog.FiringRange, MapCatalog.AmberSouk };
string[] amber = { MapCatalog.AmberSouk };
string[] range = { MapCatalog.FiringRange };
Check(MapCatalog.All.Select(m => m.Id).SequenceEqual(all), "catalog order matches local server startup order");
Check(MapCatalog.Default == MapCatalog.AmberSouk && BattleProtocol.MapId == MapCatalog.Default, "default arena");
Check(MapCatalog.Normalize(null!).SequenceEqual(amber), "absent preferences use Amber Souk");
Check(MapCatalog.Normalize(previous).SequenceEqual(all), "old three-map pool migrates in catalog order");
Check(MapCatalog.Normalize(legacy).SequenceEqual(all), "old four-map pool migrates in catalog order");
foreach (string retired in new[] { "dust2-v1", "inferno-v1" })
{
    Check(MapCatalog.Get(retired) == MapCatalog.Get(MapCatalog.AmberSouk), "legacy ID resolves to current scenes and port");
    Check(MapCatalog.Choose(new[] { retired, MapCatalog.AmberSouk }, _ => throw new Exception("Alias must not roll"))
        == MapCatalog.AmberSouk, "old and current IDs collapse before random choice");
    Check(MapCatalog.Common(new[] { new[] { retired }, amber }).SequenceEqual(amber), "old and new selections match");
}
Check(new BattleJoinRequest().MapIds.SequenceEqual(amber) && new BattleJoinResponse().MapId == MapCatalog.AmberSouk,
    "arena defaults");
Check(new DemolitionManifest().MapId == MapCatalog.AmberSouk && new MatchAssignment().MapId == MapCatalog.AmberSouk
    && new RoomView().MapIds.SequenceEqual(amber) && new DemolitionResponse().MapIds.SequenceEqual(amber), "demolition defaults");
Check(MapCatalog.Choose(range, _ => throw new Exception("Single range must not roll")) == MapCatalog.FiringRange, "fixed firing range");
for (int i = 0; i < all.Length; i++)
{
    Check(MapCatalog.Choose(all, _ => i) == all[i], "full pool reaches every map");
    Check(MapCatalog.Get(all[i]).PortOffset == i, "arena port matches local server startup index");
}
Check(MapCatalog.Get("amber-souk-v1").Name == "琥珀集市", "Amber Souk lobby name");
foreach (var scene in new[] { "AmberSouk", "AmberSoukBattleArena", "AmberSoukBattleServer" })
    Check(MapCatalog.ForScene($"Assets/Scenes/{scene}.unity")?.Id == MapCatalog.AmberSouk, "Amber Souk scene resolves");
Check(MapCatalog.ForScene("Assets/Scenes/FiringRange.unity")?.Id == MapCatalog.FiringRange, "training range resolves");
Check(MapCatalog.ForScene("Assets/Scenes/FiringRangeBattleArena.unity")?.Id == MapCatalog.FiringRange, "arena range resolves");
Check(MapCatalog.ForScene("Assets/Scenes/FiringRangeBattleServer.unity")?.Id == MapCatalog.FiringRange, "server range resolves");
Check(MapCatalog.Choose(amber, _ => throw new Exception("Single map must not roll")) == MapCatalog.AmberSouk, "fixed Amber Souk");
foreach (var invalid in new[] { Array.Empty<string>(), new[] { "unknown" }, new[] { MapCatalog.DustII, "unknown" },
    all.Concat(amber).ToArray(), legacy.Concat(amber).ToArray() })
{
    bool rejected = false; try { MapCatalog.Normalize(invalid); } catch (ArgumentException) { rejected = true; }
    Check(rejected, "invalid pool rejected");
}
Check(MapCatalog.Common(new[] { all, range }).SequenceEqual(range), "intersection");
var key = RandomNumberGenerator.GetBytes(32);
foreach (var issued in new[] { BattleTicket.Issue(key, "u1", "Player"), BattleTicket.Issue(key, "u1", "Player", MapCatalog.DustII),
    BattleTicket.Issue(key, "u1", "Player", MapCatalog.Inferno) })
    Check(BattleTicket.TryRead(key, issued, out var migrated) && migrated!.MapId == MapCatalog.AmberSouk, "default and legacy ticket map");
var token = BattleTicket.Issue(key, "u1", "Player", MapCatalog.FiringRange);
Check(BattleTicket.TryRead(key, token, out var ticket) && ticket!.MapId == MapCatalog.FiringRange, "ticket binds map");
Check(!BattleTicket.TryRead(RandomNumberGenerator.GetBytes(32), token, out _), "signature enforced");
using (var allocator = new Allocator())
using (var lobby = new DemolitionLobbyService(allocator, key))
{
    lobby.Handle("a", "A", new DemolitionRequest { Action = LobbyAction.Queue, AllowAI = true, MapIds = new[] { MapCatalog.DustII } }, 0);
    lobby.Handle("b", "B", new DemolitionRequest { Action = LobbyAction.Queue, AllowAI = true, MapIds = range }, 0);
    lobby.Tick(31); lobby.Tick(32);
    Check(allocator.Maps.Count == 2 && allocator.Maps.Values.Distinct().Count() == 2, "disjoint pools stay in separate matches");
    var a = lobby.Handle("a", "A", new DemolitionRequest(), 32).Match;
    var b = lobby.Handle("b", "B", new DemolitionRequest(), 32).Match;
    Check(a.MapId == MapCatalog.AmberSouk && allocator.Maps[a.MatchId] == a.MapId && b.MapId == MapCatalog.FiringRange,
        "legacy queue request allocates Amber Souk");
    Check(a.MatchId != b.MatchId, "isolated matches");
}
using (var allocator = new Allocator())
using (var lobby = new DemolitionLobbyService(allocator, key))
{
    for (int i = 0; i < 10; i++) lobby.Handle("u" + i, "Player", new DemolitionRequest { Action = LobbyAction.Queue, AllowAI = true,
        MapIds = i % 2 == 0 ? all : range }, 0);
    lobby.Tick(1); lobby.Tick(2);
    Check(allocator.Maps.Count == 1 && allocator.Maps.Values.Single() == MapCatalog.FiringRange, "match uses common selection");
    for (int i = 0; i < 10; i++) Check(lobby.Handle("u" + i, "Player", new DemolitionRequest(), 2).Match.MapId == MapCatalog.FiringRange, "all players agree");
}
foreach (var pool in new[] { all, range, amber, previous, legacy })
using (var allocator = new Allocator())
using (var lobby = new DemolitionLobbyService(allocator, key))
{
    var room = lobby.Handle("host", "Host", new DemolitionRequest { Action = LobbyAction.CreateRoom, AllowAI = true, MapIds = pool }, 0).Room;
    var expected = pool == legacy || pool == previous ? all : pool;
    Check(room.MapIds.SequenceEqual(expected), "room retains canonical pool");
    lobby.Handle("host", "Host", new DemolitionRequest { Action = LobbyAction.Ready, Ready = true }, 0);
    lobby.Handle("host", "Host", new DemolitionRequest { Action = LobbyAction.StartRoom }, 0);
    lobby.Tick(6); lobby.Tick(7);
    var match = lobby.Handle("host", "Host", new DemolitionRequest(), 7).Match;
    Check(expected.Contains(match.MapId) && allocator.Maps[match.MatchId] == match.MapId, "room chooses once from pool");
    Check(lobby.Handle("host", "Host", new DemolitionRequest { Action = LobbyAction.Reconnect }, 8).Match.MapId == match.MapId, "reconnect keeps map");
}
Console.WriteLine($"MAP_SELECTION_CHECKS_PASS checks={checks} (pure rules/protocol, no Unity or network processes)");

sealed class Allocator : IDemolitionAllocator
{
    public readonly Dictionary<string, string> Maps = new();
    public int Start(string id, MatchSeat[] seats, string mapId) { Maps.Add(id, mapId); return 7780; }
    public AllocationState Status(string id) => AllocationState.Ready;
    public string Result(string id) => "";
    public DemolitionResult Outcome(string id) => new();
    public void Release(string id) { }
    public void Dispose() { }
}
