// Field offsets from the x86 menu builder. A zero keep flag lets the
// compaction pass drop the current row. The second flag's role is unknown.
struct Choice {
    unsigned char beforePair[0x48];
    unsigned first, second;
    unsigned char padding[0x20];
    unsigned char keep, secondary;
};
struct Choices {
    unsigned char header[0x28];
    Choice* slots[257];
    unsigned current;
    Choices* setKeep(unsigned char);
    Choices* setSecondary(unsigned char);
    Choices* setPair(unsigned, unsigned);
};
Choices* Choices::setKeep(unsigned char flag) {
    slots[current]->keep = flag;
    return this;
}
Choices* Choices::setSecondary(unsigned char flag) {
    slots[current]->secondary = flag;
    return this;
}
Choices* Choices::setPair(unsigned a, unsigned b) {
    Choice& row = *slots[current];
    row.first = a;
    row.second = b;
    return this;
}
