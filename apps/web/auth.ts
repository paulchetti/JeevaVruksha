import type { NextAuthOptions } from "next-auth";
import CredentialsProvider from "next-auth/providers/credentials";

const issuer = process.env.OIDC_ISSUER?.replace(/\/$/, "");
const clientId = process.env.OIDC_CLIENT_ID;
const clientSecret = process.env.OIDC_CLIENT_SECRET;
const oidcConfigured = Boolean(issuer && clientId && clientSecret);
const localAccessEnabled = process.env.COLLEGE_LOCAL_AUTH_ENABLED === "true";
const apiBaseUrl =
  process.env.API_INTERNAL_BASE_URL ?? process.env.NEXT_PUBLIC_API_BASE_URL;

if (
  process.env.NODE_ENV === "production" &&
  process.env.NEXT_PHASE !== "phase-production-build" &&
  ((!oidcConfigured && !localAccessEnabled) || !process.env.NEXTAUTH_SECRET)
) {
  throw new Error(
    "Production requires OIDC or college-login credentials and NEXTAUTH_SECRET.",
  );
}

export const authOptions: NextAuthOptions = {
  secret: process.env.NEXTAUTH_SECRET,
  session: { strategy: "jwt" },
  providers: [
    ...(oidcConfigured
      ? [
          {
            id: "institution",
            name: "Institutional sign-in",
            type: "oauth" as const,
            wellKnown: `${issuer}/.well-known/openid-configuration`,
            clientId,
            clientSecret,
            idToken: true,
            checks: ["pkce", "state"] as ("pkce" | "state")[],
            authorization: { params: { scope: "openid email profile" } },
            profile(profile: {
              sub: string;
              name?: string;
              preferred_username?: string;
              email?: string;
            }) {
              return {
                id: profile.sub,
                name: profile.name ?? profile.preferred_username ?? null,
                email: profile.email ?? null,
              };
            },
          },
        ]
      : []),
    ...(localAccessEnabled && apiBaseUrl
      ? [
          CredentialsProvider({
            id: "college-credentials",
            name: "College credentials",
            credentials: {
              college: { label: "College code", type: "text" },
              username: { label: "College ID or roll number", type: "text" },
              password: { label: "Password", type: "password" },
            },
            async authorize(credentials) {
              const response = await fetch(
                `${apiBaseUrl}/v1/local-auth/login`,
                {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    tenant_slug: credentials?.college,
                    username: credentials?.username,
                    password: credentials?.password,
                  }),
                },
              );
              if (!response.ok) return null;
              const payload = (await response.json()) as {
                access_token: string;
                user: { id: string; name: string | null; role: string };
              };
              return {
                id: payload.user.id,
                name: payload.user.name ?? payload.user.role,
                role: payload.user.role,
                localAccessToken: payload.access_token,
              };
            },
          }),
        ]
      : []),
  ],
  callbacks: {
    async jwt({ token, account, user }) {
      if (account?.access_token) {
        token.apiAccessToken = account.access_token;
      }
      if (user && "localAccessToken" in user) {
        token.localAccessToken = user.localAccessToken as string;
        token.role = user.role as string;
      }
      return token;
    },
    async session({ session, token }) {
      session.user.role = token.role as string | undefined;
      return session;
    },
  },
};
