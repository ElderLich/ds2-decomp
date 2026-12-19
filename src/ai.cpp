// Only offsets and load widths are established for these two queries.
// The meaning and signedness of the returned values remain open.
struct PlayerValues {
    unsigned char unknown[4];
    unsigned value;
};
struct PlayerView {
#ifdef _WIN64
    unsigned char prefix[0x40];
    PlayerValues* values;
    unsigned char gap[0x128];
#else
    unsigned char prefix[0x24];
    PlayerValues* values;
    unsigned char gap[0xdc];
#endif
    unsigned value;
};
struct PlayerParamCalculator {
    void* dispatch;
    PlayerView* player;
    unsigned nestedValue();
    unsigned directValue();
};
unsigned PlayerParamCalculator::nestedValue() { return player->values->value; }
unsigned PlayerParamCalculator::directValue() { return player->value; }
