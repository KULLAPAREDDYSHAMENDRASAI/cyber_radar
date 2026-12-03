import { initializeApp, getApps, type FirebaseApp } from 'firebase/app';
import {
  getAuth,
  GoogleAuthProvider,
  onAuthStateChanged,
  signInWithPopup,
  type Auth,
  type User,
} from 'firebase/auth';

interface FirebaseClientConfig {
  projectId?: string;
  appId?: string;
  apiKey?: string;
  authDomain?: string;
  storageBucket?: string;
  messagingSenderId?: string;
  oAuthClientId?: string;
}

const localConfigs = import.meta.glob('../../firebase-applet-config.json', {
  eager: true,
}) as Record<string, { default?: FirebaseClientConfig } | FirebaseClientConfig>;

const rawLocalConfig = Object.values(localConfigs)[0];
const fileConfig: FirebaseClientConfig =
  rawLocalConfig && 'default' in rawLocalConfig && rawLocalConfig.default
    ? rawLocalConfig.default
    : ((rawLocalConfig as FirebaseClientConfig | undefined) ?? {});

const firebaseConfig: FirebaseClientConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || fileConfig.apiKey,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || fileConfig.authDomain,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || fileConfig.projectId,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || fileConfig.storageBucket,
  messagingSenderId:
    import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || fileConfig.messagingSenderId,
  appId: import.meta.env.VITE_FIREBASE_APP_ID || fileConfig.appId,
  oAuthClientId: import.meta.env.VITE_FIREBASE_OAUTH_CLIENT_ID || fileConfig.oAuthClientId,
};

const isFirebaseConfigured = Boolean(
  firebaseConfig.apiKey && firebaseConfig.authDomain && firebaseConfig.projectId
);

let app: FirebaseApp | null = null;
let auth: Auth | null = null;

if (isFirebaseConfigured) {
  app = getApps().length > 0 ? getApps()[0] : initializeApp(firebaseConfig);
  auth = getAuth(app);
}

export const GMAIL_SCOPES = ['https://www.googleapis.com/auth/gmail.send'];

const provider = new GoogleAuthProvider();
for (const scope of GMAIL_SCOPES) {
  provider.addScope(scope);
}

let isSigningIn = false;
// Strictly in-memory token cache (never persisted in localStorage or sessionStorage)
let cachedGmailAccessToken: string | null = null;

export function initGoogleAuth(
  onAuthSuccess?: (user: User, token: string | null) => void,
  onSignedOut?: () => void
) {
  if (!auth) {
    cachedGmailAccessToken = null;
    if (onSignedOut) {
      onSignedOut();
    }
    return () => {};
  }

  return onAuthStateChanged(auth, (user) => {
    if (user) {
      if (onAuthSuccess && !isSigningIn) {
        onAuthSuccess(user, cachedGmailAccessToken);
      }
    } else {
      cachedGmailAccessToken = null;
      if (onSignedOut) {
        onSignedOut();
      }
    }
  });
}

export async function signInWithGoogleForGmail(): Promise<{
  user: User;
  accessToken: string;
}> {
  if (!auth) {
    throw new Error(
      'Google OAuth is not configured. Copy firebase-applet-config.example.json to firebase-applet-config.json or configure VITE_FIREBASE_* environment variables.'
    );
  }
  isSigningIn = true;
  try {
    const result = await signInWithPopup(auth, provider);
    const credential = GoogleAuthProvider.credentialFromResult(result);
    if (!credential?.accessToken) {
      throw new Error('Google sign-in completed, but no Gmail access token was returned.');
    }
    cachedGmailAccessToken = credential.accessToken;
    return { user: result.user, accessToken: credential.accessToken };
  } finally {
    isSigningIn = false;
  }
}

export function getCachedGmailToken(): string | null {
  return cachedGmailAccessToken;
}

export async function signOutGoogle(): Promise<void> {
  cachedGmailAccessToken = null;
  if (auth) {
    await auth.signOut();
  }
}
