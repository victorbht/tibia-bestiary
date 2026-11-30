// Use the auth session identifier, never a rotating access token, for login-scoped snoozing.
export function weeklyReminderLoginKey(userId:string, accessToken:string, lastSignIn?:string):string {
  try {
    const payload=accessToken.split('.')[1].replace(/-/g,'+').replace(/_/g,'/');
    const sessionId=JSON.parse(atob(payload.padEnd(Math.ceil(payload.length/4)*4,'='))).session_id;
    if(typeof sessionId==='string'&&sessionId)return `${userId}:${sessionId}`;
  } catch { /* Older auth sessions can fall back to their sign-in timestamp. */ }
  return `${userId}:${lastSignIn??'session'}`;
}
