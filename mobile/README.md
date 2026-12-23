# Vocab AI — Mobile App (Flutter)

## Generate Platform Folders (first time only)
If `android/` and `ios/` directories have not been generated yet on this machine:

```bash
flutter create --platforms=android,ios .
```

(Keep the existing `lib/` and `pubspec.yaml` files — Flutter preserves them.)

## Run Locally

```bash
flutter pub get
# Android emulator (defaults to http://10.0.2.2:8000):
flutter run

# Physical device / iOS / custom host:
flutter run --dart-define=API_BASE_URL=http://<YOUR_LAN_IP>:8000
```

## Push Notifications (Firebase Cloud Messaging)
Add your Firebase configuration files (ignored by `.gitignore`):
- Android: `android/app/google-services.json`
- iOS: `ios/Runner/GoogleService-Info.plist`

Without Firebase configured, local daily reminders (`flutter_local_notifications`) still work and FCM initializes safely as a no-op.
