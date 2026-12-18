# Firebase setup

The app is configured to keep the product catalogue in SQLite and use Firebase
Authentication plus Firestore for accounts, account carts, and orders. Firebase
is opt-in: the current local demo remains available until a project is configured.

## Create and configure a Firebase project

1. Create a project in the [Firebase Console](https://console.firebase.google.com/).
2. In **Authentication → Sign-in method**, enable **Email/Password**.
3. In **Firestore Database**, create a database in production mode. Choose a
   region appropriate for the business; the app does not select one for you.
4. In **Project settings → General**, register a Web app and note its **Project
   ID** and **Web API key**.
5. In **Project settings → Service accounts**, create a service-account key for
   local development. Store the downloaded JSON outside this workspace and do
   not commit it or share it in chat.

The web API key identifies the Firebase project and is not an admin credential.
The service-account JSON grants privileged access and must remain private.

## Configure this local app

1. Copy `.env.example` to `.env`.
2. Set `FIREBASE_MODE=firebase`, `FIREBASE_PROJECT_ID`, and
   `FIREBASE_WEB_API_KEY`.
3. Set `GOOGLE_APPLICATION_CREDENTIALS` to the full path of the service-account
   JSON on this computer.
4. Start the server with `npm start` and check `http://127.0.0.1:3000/api/health`.
   The health response identifies whether Firebase or local demo mode is active.

Do not put the service-account JSON in the workspace. `.env` and service-account
JSON files are ignored by Git. On a hosted server, use the platform's workload
identity/application-default credentials instead of downloading a long-lived key.

## Data and access model

- Firebase Authentication owns user email/password authentication.
- Firestore stores account profiles, carts, and demo orders.
- SQLite remains the source of truth for products, variants, prices, and stock.
- Firestore client access is denied by `firestore.rules`; the server accesses
  Firestore through the Admin SDK after verifying an HTTP-only Firebase session
  cookie.
- Orders show a **simulated** status timeline and 3–5 business day estimate.
  Weekends are excluded but public holidays are not modeled. No carrier, payment,
  dispatch, or physical delivery is connected.
- Existing local demo users and orders are not migrated to Firebase.

The rules can be deployed from this directory after installing or invoking the
Firebase CLI and authenticating the CLI to the new project:

```powershell
npx firebase-tools deploy --only firestore:rules --project your-firebase-project-id
```

For production, also configure HTTPS, account recovery/email verification,
monitoring, privacy/terms, verified product and allergen data, and a real
fulfillment and carrier integration before showing delivery promises.

Official references:

- [Admin SDK setup](https://firebase.google.com/docs/admin/setup)
- [Firebase Auth session cookies](https://firebase.google.com/docs/auth/admin/manage-cookies)
- [Firebase Auth REST API](https://firebase.google.com/docs/reference/rest/auth)
