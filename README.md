# Noone Wallet — Android

A production-ready Android crypto wallet application built with **Jetpack Compose**, **Hilt**, **Room**, and **Clean Architecture**.

---

## Features

| Screen | Description |
|--------|-------------|
| **Welcome** | Landing screen with Create/Import wallet options |
| **Create Wallet** | Generate a new wallet with password protection |
| **Import Wallet** | Restore an existing wallet from a 12/24-word seed phrase |
| **Home / Dashboard** | Portfolio balance card, asset list, quick actions |
| **Send** | Send crypto to any address with fee estimation |
| **Receive** | Display wallet address + auto-generated QR code |
| **Transaction History** | Full transaction list with status badges |
| **Settings** | Biometric lock, display currency, backup, about |

---

## Architecture

```
app/
└── src/main/java/com/noone/wallet/
    ├── data/                    # Data layer
    │   ├── local/               # Room DB, DAOs, DataStore
    │   ├── remote/              # Retrofit API, DTOs
    │   └── repository/          # Repository implementations
    ├── di/                      # Hilt modules
    ├── domain/                  # Domain layer (pure Kotlin)
    │   ├── model/               # Domain models
    │   ├── repository/          # Repository interfaces
    │   └── usecase/             # Business logic use cases
    ├── presentation/            # UI layer (Jetpack Compose)
    │   ├── navigation/          # NavGraph + Screen routes
    │   ├── theme/               # Material3 theme, colors, typography
    │   ├── home/                # Home screen + ViewModel
    │   ├── onboarding/          # Welcome, Create, Import screens
    │   ├── send/                # Send screen + ViewModel
    │   ├── receive/             # Receive screen + ViewModel
    │   ├── transactions/        # Transaction history
    │   └── settings/            # Settings screen + ViewModel
    └── util/                    # Extensions, Result, Constants
```

**Pattern:** MVVM + Clean Architecture  
**DI:** Hilt  
**UI:** Jetpack Compose + Material 3  
**Async:** Kotlin Coroutines + Flow  
**Local storage:** Room (SQLite) + DataStore Preferences  
**Network:** Retrofit + OkHttp  
**QR codes:** ZXing core  
**Logging:** Timber (debug only)

---

## Tech Stack

| Library | Version |
|---------|---------|
| Kotlin | 2.1.0 |
| Android Gradle Plugin | 8.7.3 |
| Compose BOM | 2024.12.01 |
| Hilt | 2.54 |
| Room | 2.6.1 |
| Navigation Compose | 2.8.5 |
| Retrofit | 2.11.0 |
| OkHttp | 4.12.0 |
| DataStore | 1.1.1 |
| Coroutines | 1.9.0 |
| Coil | 2.7.0 |
| ZXing | 3.5.3 |
| Timber | 5.0.1 |

---

## Build & Run

### Prerequisites
- Android Studio Ladybug (2024.2) or newer
- JDK 17
- Android SDK 35

### Setup

1. Clone the repository
2. Generate the Gradle wrapper (one-time):
   ```sh
   gradle wrapper --gradle-version 8.11.1
   ```
3. Open in Android Studio and sync Gradle
4. Run on emulator or device (API 26+)

### Build variants

| Variant | Description |
|---------|-------------|
| `debug` | Development build — logging enabled, no obfuscation |
| `release` | Production build — R8 minification + obfuscation |

### Release signing

Set the following environment variables (or populate `signingConfigs.release` in `app/build.gradle.kts`):

```
KEYSTORE_PATH=path/to/keystore.jks
KEYSTORE_PASSWORD=...
KEY_ALIAS=...
KEY_PASSWORD=...
```

---

## Production Checklist

- [x] R8/ProGuard rules for Hilt, Room, Retrofit, Gson, Coroutines
- [x] `allowBackup=false` to prevent accidental data exposure
- [x] `networkSecurityConfig` enforces HTTPS; cleartext disabled
- [x] Backup rules exclude database and shared preferences
- [x] Timber logging stripped in release builds
- [x] `debuggable=false` in release build type
- [x] Minimum SDK 26 (supports ~96% of active devices)
- [x] Edge-to-edge display with proper insets
- [x] Splash screen API integrated
- [x] Proper null safety throughout (Kotlin + sealed Result)

---

## License

```
Copyright 2025 Noone Wallet

Licensed under the Apache License, Version 2.0
```
