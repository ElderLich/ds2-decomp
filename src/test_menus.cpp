// Partial menu views. Virtual declarations 0-7 reserve unknown slots.
// Field names describe the observed data flow. No object is constructed.
#ifdef _WIN64
enum { childFlag = 0x1e, childValue = 0x28, dispatchAt = 0x50, childAt = 0xd0,
       modeAt = 0x18, valueAt = 0x28, argumentAt = 0x1ca8, gateAt = 0x20f8 };
#else
enum { childFlag = 0x12, childValue = 0x18, dispatchAt = 0x34, childAt = 0x70,
       modeAt = 0x0c, valueAt = 0x18, argumentAt = 0xf08, gateAt = 0x114c };
#endif
struct MenuGroup {
    virtual void slot0();
    virtual void slot1();
    virtual void slot2();
    virtual void slot3();
    virtual void slot4();
    virtual void slot5();
    virtual void slot6();
    virtual void slot7();
    virtual void slot8();
    unsigned char unknown[childFlag - sizeof(void*)];
    unsigned char flag;
    unsigned char gap[childValue - childFlag - 1];
    unsigned value;
};

struct MenuDispatcher {
    virtual bool submit(MenuGroup*);
};

struct LevelUpDispatcher : MenuDispatcher {
    unsigned char unknown[childAt - dispatchAt - sizeof(MenuDispatcher)];
    MenuGroup child;
    int childClear();
};
int LevelUpDispatcher::childClear() { return !child.flag; }

struct LevelUpMenu {
    unsigned char unknown[modeAt];
    unsigned mode;
    unsigned char gap0[valueAt - modeAt - sizeof(unsigned)];
    unsigned value;
    unsigned char gap1[dispatchAt - valueAt - sizeof(unsigned)];
    LevelUpDispatcher dispatcher;
    unsigned char gap2[argumentAt - dispatchAt - sizeof(LevelUpDispatcher)];
    void* argument;
    unsigned char gap3[0x100];
    unsigned char flag;

#ifndef _WIN64
    void setMode(void*, void*);
#endif
    void submitChild();
};

// The Scholar slot overlaps an unresolved earlier entry.
#ifndef _WIN64
void LevelUpMenu::setMode(void*, void* arg) {
    argument = arg;
    mode = 1;
}
#endif

void LevelUpMenu::submitChild() {
    MenuGroup& group = dispatcher.child;
    group.value = value + (flag ? 2 : 3);
    group.slot8();
    dispatcher.submit(&group);
}

struct SpellBookSelectMenu {
    unsigned char unknown[dispatchAt];
    MenuDispatcher dispatcher;
    unsigned char gap[gateAt - dispatchAt - sizeof(MenuDispatcher)];
    unsigned char gate;
    MenuGroup child;
    void submitChild();
};
void SpellBookSelectMenu::submitChild() {
    if (gate > 0 && !child.flag)
        dispatcher.submit(&child);
}
