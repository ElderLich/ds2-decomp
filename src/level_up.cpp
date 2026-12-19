// Partial views for ChrEventLevelUpActionCtrl slots 10 and 13.
// The meaning of the three flags and the returned codes is still open.
#ifdef _WIN64
enum { flagsOffset = 0xfc, stateOffset = 0xc8 };
#else
enum { flagsOffset = 0xbc, stateOffset = 0x9c };
#endif
struct LevelState {
    unsigned char unknown[flagsOffset];
    unsigned flags;
};
struct LevelActor {
    unsigned char unknown[stateOffset];
    LevelState* state;
};
struct LevelActionArgs {
    LevelActor* actor;
};
struct LevelUpAction {
    unsigned select10(void*, const LevelActionArgs*);
    unsigned select13(void*, const LevelActionArgs*);
};

unsigned LevelUpAction::select10(void*, const LevelActionArgs* args) {
    const LevelState* state = args->actor->state;
    // VC11 uses direct bit tests. VC10 matches after Boolean conversion.
#ifdef _WIN64
    if (state->flags & (1u << 24)) return 4;
    if (state->flags & (1u << 25)) return 5;
    return 2u | ((state->flags >> 23) & 1u);
#else
    const bool flag24 = (state->flags & (1u << 24)) != 0;
    const bool flag25 = (state->flags & (1u << 25)) != 0;
    const bool flag23 = (state->flags & (1u << 23)) != 0;
    if (flag24) return 4;
    if (flag25) return 5;
    if (flag23) return 3;
    return 2;
#endif
}

unsigned LevelUpAction::select13(void*, const LevelActionArgs* args) {
    const LevelState* state = args->actor->state;
#ifdef _WIN64
    if (state->flags & (1u << 24)) return 4;
    return (state->flags & (1u << 25)) ? 5 : 2;
#else
    const bool flag24 = (state->flags & (1u << 24)) != 0;
    const bool flag25 = (state->flags & (1u << 25)) != 0;
    if (flag24) return 4;
    return flag25 ? 5 : 2;
#endif
}
