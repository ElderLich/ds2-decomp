// Field names describe the observed interface. Unknown storage stays opaque.
// These partial views are sufficient for compiling individual functions.
using u8 = unsigned char;
using u16 = unsigned short;
using u32 = unsigned int;
struct MenuRow { u8 unknown[24]; };

struct TopGroup {
#ifdef _WIN64
    u8 prefix[0x38];
#else
    u8 prefix[0x28];
#endif
    void* context;
    int count;
    MenuRow* rows;

    void* getContext();
    int getCount();
    MenuRow* rowAt(int index, void* unused);
};
void* TopGroup::getContext() { return context; }
int TopGroup::getCount() { return count; }

// Only the upper bound is checked in this interface.
MenuRow* TopGroup::rowAt(int index, void*) {
    return index < count ? &rows[index] : nullptr;
}

struct BonfireOperator {
#ifdef _WIN64
    u8 prefix[0x60];
    u32 phase;
    bool pending();
#else
    u8 prefix[0x18];
    u32 phase;
    int pending();
#endif
};
#ifdef _WIN64
bool BonfireOperator::pending() { return phase != 2; }
#else
int BonfireOperator::pending() { return phase != 2; }
#endif

struct ActionContext { u8 unknown[32]; u8 flag; };
struct SubAction {
    void* dispatch;
    // Independent byte tests and setters in the sub-action interface.
    bool first, second;
    void setFirst();
    void setSecond();
#ifndef _WIN64
    bool getFirst();
    bool getSecond();
#endif
};
struct KindleController : SubAction {
    // Slots 2, 6 and 7 are shared constants. Their roles are unresolved.
    float unitValue(void*);
    bool slot6(void*, void*);
    bool slot7();
    void reset();
    unsigned actionMask(void*, const u32* kind);
    void clearFlag(ActionContext* ctx, void*);
};
void KindleController::reset() {
    first = false;
    second = false;
}
void SubAction::setFirst() { first = true; }
void SubAction::setSecond() { second = true; }
#ifndef _WIN64
bool SubAction::getFirst() { return first; }
bool SubAction::getSecond() { return second; }
#endif
float KindleController::unitValue(void*) { return 1.0f; }
bool KindleController::slot6(void*, void*) { return false; }
bool KindleController::slot7() { return true; }
unsigned KindleController::actionMask(void*, const u32* kind) {
    return *kind == 13 ? 8u : 0u;
}
void KindleController::clearFlag(ActionContext* ctx, void*) { ctx->flag = 0; }
