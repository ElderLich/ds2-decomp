// The cleared field is pointer-sized in each image. Its type is tentative.
struct TimelineFade {
#ifdef _WIN64
    unsigned char prefix[0x30];
#else
    unsigned char prefix[0x20];
#endif
    void* target;
    void clear(void*, void*);
};
void TimelineFade::clear(void*, void*) { target = nullptr; }

#ifndef _WIN64
struct AnimationEntry {
    void* value;
    unsigned char unknown[16];
};
struct AnimationContainer {
    unsigned char prefix[8];
    AnimationEntry* entries;
    int count;
    int getCount();
    void* getEntry(int index);
};
int AnimationContainer::getCount() { return count; }
void* AnimationContainer::getEntry(int index) { return entries[index].value; }
#endif
