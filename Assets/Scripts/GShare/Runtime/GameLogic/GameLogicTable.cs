using System;
using System.Collections.Generic;

namespace OperationBlacktide.Shared.GameLogic
{
    [Serializable]
    public sealed class GameLogicTable
    {
        public GameLogicInfo[] modes;

        public void Validate()
        {
            if (modes == null || modes.Length == 0) throw new ArgumentException("玩法表不能为空");
            var ids = new HashSet<int>();
            var keys = new HashSet<string>();
            foreach (var mode in modes)
            {
                if (mode == null) throw new ArgumentException("玩法表不能包含空记录");
                mode.Validate();
                if (!ids.Add(mode.configId)) throw new ArgumentException("玩法 ID 重复：" + mode.configId);
                if (!keys.Add(mode.id)) throw new ArgumentException("玩法标识重复：" + mode.id);
            }
        }

        public GameLogicInfo Find(int configId) => Array.Find(modes, mode => mode.configId == configId);
        public GameLogicInfo Find(string id) => Array.Find(modes, mode => mode.id == id);
    }
}
