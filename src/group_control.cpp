// Partial views of two distinct objects. Placeholder virtual declarations only
// preserve slot positions. State and key names describe observed comparisons.
// The pointer list returned by slot 33 is distinct from the rows in slot 35.
struct GroupEntry {
    virtual void slot0() = 0;
    virtual bool active() = 0;
    virtual void slot2() = 0;
    virtual void slot3() = 0;
    virtual void slot4() = 0;
    virtual void slot5() = 0;
    virtual void slot6() = 0;
    virtual void slot7() = 0;
    virtual void slot8() = 0;
    virtual void slot9() = 0;
    virtual void slot10() = 0;
    virtual void slot11() = 0;
    virtual void slot12() = 0;
    virtual void slot13() = 0;
    virtual void slot14() = 0;
    virtual void slot15() = 0;
    virtual void slot16() = 0;
    virtual void process() = 0;
    unsigned state;
    unsigned char unknown[4];
    unsigned key;
};
struct GroupControl {
    virtual void slot0() = 0;
    virtual void slot1() = 0;
    virtual void slot2() = 0;
    virtual void setAll2();
    virtual void clear4();
    virtual void clear2();
    virtual void setAll1();
    virtual void select(unsigned index);
    virtual void selectKey();
    virtual bool anyActive();
    virtual void slot10() = 0;
    virtual void slot11() = 0;
    virtual void slot12() = 0;
    virtual void slot13() = 0;
    virtual void slot14() = 0;
    virtual void slot15() = 0;
    virtual void slot16() = 0;
    virtual void slot17() = 0;
    virtual void slot18() = 0;
    virtual void slot19() = 0;
    virtual void slot20() = 0;
    virtual void slot21() = 0;
    virtual void slot22() = 0;
    virtual void processKeys();
    virtual void slot24() = 0;
    virtual void slot25() = 0;
    virtual void slot26() = 0;
    virtual void slot27() = 0;
    virtual void slot28() = 0;
    virtual void slot29() = 0;
    virtual void slot30() = 0;
    virtual void slot31() = 0;
    virtual void slot32() = 0;
    virtual GroupEntry** entries() = 0;
    virtual int count() = 0;
    virtual void* cell(int, int) = 0;
    virtual int firstExtent() = 0;
    virtual int secondExtent() = 0;
    virtual void finish() = 0;
#ifdef _WIN64
    unsigned char unknown[0x20];
#else
    unsigned char unknown[0x14];
#endif
    unsigned key;
};

void GroupControl::setAll2() {
    GroupEntry** items = entries();
    if (!items) return;
    const int n = count();
    for (int i = 0; i < n; ++i, ++items)
        (*items)->state = 2;
}

void GroupControl::clear4() {
    GroupEntry** items = entries();
    if (!items) return;
    const int n = count();
    for (int i = 0; i < n; ++i, ++items)
        if ((*items)->state == 4) (*items)->state = 3;
}

void GroupControl::clear2() {
    GroupEntry** items = entries();
    if (!items) return;
    const int n = count();
    for (int i = 0; i < n; ++i, ++items)
        if ((*items)->state == 2) (*items)->state = 3;
}

void GroupControl::setAll1() {
    GroupEntry** items = entries();
    if (!items) return;
    const int n = count();
    for (int i = 0; i < n; ++i, ++items)
        (*items)->state = 1;
}

void GroupControl::select(unsigned index) {
    clear4();
    if (index >= static_cast<unsigned>(count())) return;
    GroupEntry** items = entries();
    if (items) items[index]->state = 4;
}

void GroupControl::selectKey() {
    GroupEntry** items = entries();
    if (items) {
        const int n = count();
        for (int i = 0; i < n; ++i, ++items)
            if ((*items)->key == key) (*items)->state = 4;
    }
    finish();
}

bool GroupControl::anyActive() {
    GroupEntry** items = entries();
    if (items) {
        const int n = count();
        for (int i = 0; i < n; ++i, ++items)
            if ((*items)->active()) return true;
    }
    return false;
}

// Skip only the last key that passed the predicate. A failed
// predicate leaves that key unchanged.
void GroupControl::processKeys() {
    bool found = false;
    unsigned last = 0;
    GroupEntry** items = entries();
    if (!items) return;
    const int n = count();
    for (int i = 0; i < n; ++i, ++items) {
        if (found && (*items)->key == last) continue;
        (*items)->process();
        if ((*items)->active()) {
            found = true;
            last = (*items)->key;
        }
    }
}
