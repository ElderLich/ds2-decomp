// Field offsets from the x86 menu builder. A zero keep flag lets the
// compaction pass drop the current row. The next flag selects a dialog
// argument and state. Its effect on user interaction remains uncertain.
struct Choice {
    unsigned char beforePair[0x48];
    unsigned first, second;
    unsigned char padding[0x20];
    unsigned char keep, secondary;
};
struct Choices {
    unsigned char header[0x2c];
    // Both append paths pass this array to a helper that increments
    // its +0x400 count, checks capacity and fills the last element.
    Choice* slots[256];
    unsigned count;
    Choices* setKeep(unsigned char);
    Choices* setSecondary(unsigned char);
    Choices* setPair(unsigned, unsigned);
};
Choices* Choices::setKeep(unsigned char flag) {
    slots[count - 1]->keep = flag;
    return this;
}
Choices* Choices::setSecondary(unsigned char flag) {
    slots[count - 1]->secondary = flag;
    return this;
}
Choices* Choices::setPair(unsigned a, unsigned b) {
    Choice& row = *slots[count - 1];
    row.first = a;
    row.second = b;
    return this;
}
