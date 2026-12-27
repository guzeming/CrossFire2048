using OperationBlacktide.Server.Chat;
using OperationBlacktide.Shared.Protocol;

// Pure routing checks: no server processes, TCP clients, Unity or player accounts.
var alice = new ChatPeer("a", "Alice");
var bob = new ChatPeer("b", "Bob");
var eve = new ChatPeer("e", "Eve");
var online = new[] { alice, bob, eve };
var party = new[] { "a", "b" };
int checks = 0;
void Check(bool ok) { checks++; if (!ok) throw new Exception("Chat check failed: " + checks); }
ChatSendRequest Request(ChatChannel channel, string target = "") => new() { Channel = channel, Text = "你好 <b>朋友</b>", Recipient = target };
void Reject(Action action) { try { action(); } catch (ArgumentException) { checks++; return; } throw new Exception("Invalid route accepted"); }
Check(ChatRouter.Select(Request(ChatChannel.World),alice,online,party).Select(p=>p.Id).SequenceEqual(new[]{"a","b","e"}));
Check(ChatRouter.Select(Request(ChatChannel.Party),alice,online,party).Select(p=>p.Id).SequenceEqual(new[]{"a","b"}));
Check(ChatRouter.Select(Request(ChatChannel.Private,"bOB"),alice,online,party).Single().Id=="b");
Reject(()=>ChatRouter.Select(Request(ChatChannel.Party),eve,online,party));
Reject(()=>ChatRouter.Select(Request(ChatChannel.Party),alice,online,Array.Empty<string>()));
Reject(()=>ChatRouter.Select(Request(ChatChannel.Private,"missing"),alice,online,party));
Reject(()=>ChatRouter.Select(Request(ChatChannel.Private,"Alice"),alice,online,party));
Reject(()=>ChatRouter.Select(Request(ChatChannel.Private,"b"),alice,online,party)); // User IDs are not accepted as account names.
Reject(()=>ChatRouter.Select(Request(ChatChannel.AI),alice,online,party));
Reject(()=>ChatRouter.Select(Request((ChatChannel)999),alice,online,party));
Check(ChatRouter.Select(Request(ChatChannel.Party),alice,new[]{alice,eve},party).Single().Id=="a");
Check(ChatRouter.Select(Request(ChatChannel.Party),alice,online,new[]{"a","e"}).All(p=>p.Id!="b"));
Reject(()=>ChatRouter.Select(Request(ChatChannel.Private,"Bob"),alice,new[]{alice,eve},party));
Check(ChatRules.ValidateText(" ").Length>0);
Check(ChatRules.ValidateText("你好\n别人：伪造消息").Length>0);
Check(ChatRules.ValidateText(new string('字',301)).Length>0);
Check(ChatRules.ValidateText(new string('字',300)).Length==0);
Check(ChatRules.ValidateText("中文 English 😀").Length==0);
Console.WriteLine($"CHAT_RULES_PASS: {checks} routing, privacy, offline-target and text-limit checks; no network clients started.");
