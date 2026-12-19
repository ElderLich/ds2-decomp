// Partial views from the three item table lookups. The observed pointer
// gates access to an embedded table. Its lifecycle remains open.
struct ItemTable {
    void* unknown[2];
    void* data;
};
struct ItemResource {
#ifdef _WIN64
    unsigned char prefix[0xc8];
#else
    unsigned char prefix[0x8c];
#endif
    ItemTable table;
};
struct ItemHandle {
    ItemResource* resource;
    void* unknown;
};
struct ItemTables {
    void* prefix;
    ItemHandle items;
    ItemHandle types;
    ItemHandle usages;

    ItemTable* itemTable();
    ItemTable* typeTable();
    ItemTable* usageTable();
};

ItemTable* ItemTables::itemTable() {
    return items.resource->table.data ? &items.resource->table : nullptr;
}

ItemTable* ItemTables::typeTable() {
    return types.resource->table.data ? &types.resource->table : nullptr;
}

ItemTable* ItemTables::usageTable() {
    return usages.resource->table.data ? &usages.resource->table : nullptr;
}
