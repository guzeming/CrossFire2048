using System;
using System.Collections.Generic;

namespace OperationBlacktide.Shared.Combat
{
    [Serializable]
    public sealed class WeaponTable
    {
        public WeaponInfo[] weapons;

        public void Validate()
        {
            if (weapons == null || weapons.Length == 0) throw new ArgumentException("武器表不能为空");
            var ids = new HashSet<int>();
            var keys = new HashSet<string>();
            foreach (var weapon in weapons)
            {
                if (weapon == null) throw new ArgumentException("武器表不能包含空记录");
                weapon.Validate();
                if (!ids.Add(weapon.configId)) throw new ArgumentException("武器 ID 重复：" + weapon.configId);
                if (!keys.Add(weapon.id)) throw new ArgumentException("武器标识重复：" + weapon.id);
            }
        }

        public WeaponInfo Find(int configId) => Array.Find(weapons, weapon => weapon.configId == configId);
        public WeaponInfo Find(string id) => Array.Find(weapons, weapon => weapon.id == id);
    }
}
