// Slot 1 of each SaveData table reports a constant. Adjacent methods
// use ten of these values as buffer lengths in both editions. The numbers
// alone do not describe the on-disk format or prove save compatibility.
struct PlayerRecord { unsigned extent(); };
struct GameRecord { unsigned extent(); };
struct OptionRecord { unsigned extent(); };
struct LoadInfoRecord { unsigned extent(); };
struct ShopLineupRecord { unsigned extent(); };
struct NetworkRecord { unsigned extent(); };
struct ObjectRecord { unsigned extent(); };
struct EnemyRecord { unsigned extent(); };
struct GeneratorRecord { unsigned extent(); };
struct EventRecord { unsigned extent(); };
struct InventoryRecord { unsigned extent(); };
struct ItemPackRecord { unsigned extent(); };
struct CollectedItemRecord { unsigned extent(); };

unsigned PlayerRecord::extent() { return 860; }
unsigned GameRecord::extent() { return 1136; }
unsigned OptionRecord::extent() { return 812; }
unsigned LoadInfoRecord::extent() { return 4976; }
unsigned ShopLineupRecord::extent() { return 4004; }
unsigned NetworkRecord::extent() { return 1564; }
unsigned ObjectRecord::extent() { return 203120; }
unsigned EnemyRecord::extent() { return 39984; }
unsigned GeneratorRecord::extent() { return 118944; }
unsigned EventRecord::extent() { return 8648; }
unsigned InventoryRecord::extent() { return 65724; }
unsigned ItemPackRecord::extent() { return 5012; }
unsigned CollectedItemRecord::extent() { return 1540; }
