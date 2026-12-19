// Partial views inferred from KatanaMainApp construction, setup and shutdown.
// The role of the service and the meaning of the startup value remain open.
struct AppOptions {
#ifdef _WIN64
    unsigned char unknown[0x4c];
#else
    unsigned char unknown[0x44];
#endif
    unsigned value;
};

struct MainApp {
#ifdef _WIN64
    unsigned char prefix[0x358];
    void* service;
    unsigned char gap[0x18];
#else
    unsigned char prefix[0x194];
    void* service;
    unsigned char gap[8];
#endif
    unsigned startupValue;

    bool configure(AppOptions*);
    void* getService();
    unsigned getStartupValue();
};

void* MainApp::getService() { return service; }
unsigned MainApp::getStartupValue() { return startupValue; }

bool MainApp::configure(AppOptions* options) {
#ifdef _WIN64
    options->value = 31;
#else
    options->value = 29;
#endif
    return true;
}

// Slot 16 consumes the slot 18 result. Slot 15 also uses this field as
// an object pointer. The type and lifetime of the object are still unknown.
struct ObjectEvent {
#ifdef _WIN64
    unsigned char prefix[0xd0];
#else
    unsigned char prefix[0x88];
#endif
    void* object;
    void* getObject();
};
void* ObjectEvent::getObject() { return object; }
