// Field names describe the observed interface. Unknown storage stays opaque.
// These partial views are sufficient for compiling individual functions.
typedef unsigned char u8;
typedef unsigned int u32;
struct MenuRow { u8 unknown[24]; };

// Slots 35-37 form a two-axis interface. The top list indexes the first
// axis, icon help indexes the second, and the transition list uses both.
// Only upper bounds are checked. Callers must supply nonnegative indices.
#ifdef _WIN64
enum { groupPrefix = 0x38 };
#else
enum { groupPrefix = 0x28 };
#endif
struct SingleAxisFields {
    u8 prefix[groupPrefix];
    void* context;
    int count;
    MenuRow* rows;
};

// Several x86 slots share entry points across these tables. Model
// each distinct address only once. Scholar has more separate bodies.
struct TopGroup : SingleAxisFields {
    void* getContext();
    int getCount();
    MenuRow* rowAt(int first, int second);
#ifdef _WIN64
    int firstExtent();
#endif
    int secondExtent();
};
void* TopGroup::getContext() { return context; }
int TopGroup::getCount() { return count; }
MenuRow* TopGroup::rowAt(int first, int) {
    return first < count ? &rows[first] : nullptr;
}
#ifdef _WIN64
int TopGroup::firstExtent() { return count; }
#endif
int TopGroup::secondExtent() { return 1; }

struct IconHelp : SingleAxisFields {
    MenuRow* rowAt(int first, int second);
#ifdef _WIN64
    void* getContext();
    int getCount();
    int firstExtent();
    int secondExtent();
#endif
};
MenuRow* IconHelp::rowAt(int, int second) {
    return second < count ? &rows[second] : nullptr;
}
#ifdef _WIN64
void* IconHelp::getContext() { return context; }
int IconHelp::getCount() { return count; }
int IconHelp::firstExtent() { return 1; }
int IconHelp::secondExtent() { return count; }
#endif

struct TransitionList {
    u8 prefix[groupPrefix];
    void* context;
    int count;
    int firstCount, secondCount;
    MenuRow** grid;

#ifdef _WIN64
    void* getContext();
    int getCount();
#endif
    MenuRow* cellAt(int first, int second);
    int firstExtent();
    int secondExtent();
};
#ifdef _WIN64
void* TransitionList::getContext() { return context; }
int TransitionList::getCount() { return count; }
#endif
MenuRow* TransitionList::cellAt(int first, int second) {
    if (first < firstCount && second < secondCount)
        return &grid[first][second];
    return nullptr;
}
int TransitionList::firstExtent() { return firstCount; }
int TransitionList::secondExtent() { return secondCount; }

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
