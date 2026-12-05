/**
 * VELVORAX Careers - Supabase Client Integration
 * Handles public client access, auth tokens, and session persistence.
 */

export const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || "";
export const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || "";

export interface SupabaseAuthSession {
  access_token: string;
  refresh_token?: string;
  user: {
    id: string;
    email: string;
    user_metadata?: Record<string, any>;
  };
}

/**
 * Returns true if Supabase frontend environment variables are configured.
 */
export function isSupabaseConfigured(): boolean {
  return Boolean(SUPABASE_URL && SUPABASE_ANON_KEY);
}

/**
 * Sign in using Supabase Auth REST endpoint (zero-dependency compatible)
 */
export async function supabaseSignInWithPassword(email: string, password: string):Promise<{ session?: SupabaseAuthSession; error?: string }> {
  if (!isSupabaseConfigured()) {
    return { error: "Supabase URL and Publishable Key are not configured." };
  }

  try {
    const res = await fetch(`${SUPABASE_URL.replace(/\/+$/, "")}/auth/v1/token?grant_type=password`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        apikey: SUPABASE_ANON_KEY,
      },
      body: JSON.stringify({ email, password }),
    });

    const data = await res.json();
    if (!res.ok) {
      return { error: data.error_description || data.msg || data.message || "Failed to sign in with Supabase Auth." };
    }

    return {
      session: {
        access_token: data.access_token,
        refresh_token: data.refresh_token,
        user: data.user,
      },
    };
  } catch (err: any) {
    return { error: err.message || "Network error connecting to Supabase Auth." };
  }
}

/**
 * Sign up using Supabase Auth REST endpoint
 */
export async function supabaseSignUp(
  email: string,
  password: string,
  metadata?: Record<string, any>
): Promise<{ user?: any; error?: string }> {
  if (!isSupabaseConfigured()) {
    return { error: "Supabase URL and Publishable Key are not configured." };
  }

  try {
    const res = await fetch(`${SUPABASE_URL.replace(/\/+$/, "")}/auth/v1/signup`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        apikey: SUPABASE_ANON_KEY,
      },
      body: JSON.stringify({
        email,
        password,
        data: metadata,
      }),
    });

    const data = await res.json();
    if (!res.ok) {
      return { error: data.error_description || data.msg || data.message || "Failed to register with Supabase Auth." };
    }

    return { user: data.user || data };
  } catch (err: any) {
    return { error: err.message || "Network error during Supabase registration." };
  }
}
