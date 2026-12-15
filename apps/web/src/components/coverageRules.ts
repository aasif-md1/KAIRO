interface VulnRule {
  id: string;
  name: string;
  category: "access_control" | "secrets" | "injection" | "config";
  severity: "critical" | "high" | "medium" | "low";
  layer: "Static" | "Logic" | "Dynamic";
  cwe: string;
  owasp: string;
  description: string;
  detection: string;
  vulnerableCode: string;
  fixedCode: string;
}

export const RULES: VulnRule[] = [
  {
    id: "KR-V01",
    name: "Missing Authentication on State-Changing Routes",
    category: "access_control",
    severity: "high",
    layer: "Static",
    cwe: "CWE-306",
    owasp: "A01:2021",
    description: "Unauthenticated callers can trigger POST, PUT, or DELETE endpoints that mutate application data.",
    detection: "Static AST analysis indexes HTTP verbs and identifies missing authentication middleware on routes performing database writes or updates.",
    vulnerableCode: `// Missing auth middleware on order creation
app.post('/api/orders', async (req, res) => {
  const order = await db.orders.create({ data: req.body });
  res.status(201).json(order);
});`,
    fixedCode: `// Require verified session token before mutation
app.post('/api/orders', requireAuth, async (req, res) => {
  const order = await db.orders.create({
    data: { ...req.body, userId: req.user.id }
  });
  res.status(201).json(order);
});`,
  },
  {
    id: "KR-V02",
    name: "Cross-Account Object Access (IDOR)",
    category: "access_control",
    severity: "critical",
    layer: "Dynamic",
    cwe: "CWE-639",
    owasp: "A01:2021",
    description: "Endpoints accept record identifiers without verifying that the requesting user owns the object.",
    detection: "Dynamic sandbox replays simulated tenant requests with mismatched session tokens to verify if arbitrary object IDs return 200 OK.",
    vulnerableCode: `// Accepts order ID from path without checking user ownership
app.get('/api/orders/:id', requireAuth, async (req, res) => {
  const order = await db.orders.findById(req.params.id);
  res.json(order);
});`,
    fixedCode: `// Query scoped to authenticated user ID
app.get('/api/orders/:id', requireAuth, async (req, res) => {
  const order = await db.orders.findOne({
    where: { id: req.params.id, userId: req.user.id }
  });
  if (!order) return res.status(404).json({ error: "Not found" });
  res.json(order);
});`,
  },
  {
    id: "KR-V03",
    name: "Privilege Escalation via Role Tampering",
    category: "access_control",
    severity: "high",
    layer: "Dynamic",
    cwe: "CWE-269",
    owasp: "A01:2021",
    description: "Attackers supply modified role parameters in request payloads to grant administrative rights.",
    detection: "Synthesizes payloads injecting administrative role keys (`role: 'admin'`, `is_staff: true`) during profile updates.",
    vulnerableCode: `// User profile update accepts arbitrary role field
app.put('/api/users/profile', requireAuth, async (req, res) => {
  await db.users.update(req.user.id, req.body);
  res.json({ ok: true });
});`,
    fixedCode: `// Explicit allowlist of editable profile fields
app.put('/api/users/profile', requireAuth, async (req, res) => {
  const { name, bio } = req.body;
  await db.users.update(req.user.id, { name, bio });
  res.json({ ok: true });
});`,
  },
  {
    id: "KR-V04",
    name: "Client-Side-Only Access Control",
    category: "access_control",
    severity: "high",
    layer: "Logic",
    cwe: "CWE-602",
    owasp: "A01:2021",
    description: "Security checks implemented in frontend components without corresponding server-side enforcement.",
    detection: "Traces backend handler logic for administrative endpoints to confirm whether server-side authorization guards exist.",
    vulnerableCode: `// Server assumes caller verified isAdmin on frontend
app.delete('/api/admin/tenants/:id', async (req, res) => {
  await db.tenants.delete(req.params.id);
  res.status(204).end();
});`,
    fixedCode: `// Enforce role authorization server-side
app.delete('/api/admin/tenants/:id', requireAdmin, async (req, res) => {
  await db.tenants.delete(req.params.id);
  res.status(204).end();
});`,
  },
  {
    id: "KR-V05",
    name: "Committed Cloud and SaaS Secrets",
    category: "secrets",
    severity: "critical",
    layer: "Static",
    cwe: "CWE-798",
    owasp: "A07:2021",
    description: "High-entropy API keys, private tokens, or access credentials hardcoded directly into source files.",
    detection: "Regular expression pattern matching and Shannon entropy scoring across all source files, checking against known key formats.",
    vulnerableCode: `// Hardcoded third-party payment secret
const stripe = new Stripe('sk_live_sample_placeholder_key_demo');`,
    fixedCode: `// Load secret securely from environment variable
const stripe = new Stripe(process.env.STRIPE_SECRET_KEY);`,
  },
  {
    id: "KR-V06",
    name: "Database Credentials in Repository Files",
    category: "secrets",
    severity: "critical",
    layer: "Static",
    cwe: "CWE-259",
    owasp: "A07:2021",
    description: "Database connection strings containing plaintext usernames and passwords committed to git.",
    detection: "AST scanner detects database URI literals containing protocol schemes (`postgres://`, `mongodb://`) with embedded credentials.",
    vulnerableCode: `// Plaintext connection string with credentials
const client = new MongoClient('mongodb://admin:p@ssw0rd123@db.prod.internal:27017');`,
    fixedCode: `// Read connection URI from environment configuration
const client = new MongoClient(process.env.DATABASE_URL);`,
  },
  {
    id: "KR-V07",
    name: "JWT Secrets with Weak Entropy",
    category: "secrets",
    severity: "high",
    layer: "Static",
    cwe: "CWE-326",
    owasp: "A02:2021",
    description: "JWT signing secrets set to easily guessable words or default template values.",
    detection: "Compares signing key literals against dictionaries of common developer boilerplate keys ('secret', 'test1234', 'jwt_secret').",
    vulnerableCode: `// Guessable default signing secret
const token = jwt.sign(payload, 'mysecretkey123', { expiresIn: '1h' });`,
    fixedCode: `// High-entropy secret from vault or environment
const token = jwt.sign(payload, process.env.JWT_SIGNING_SECRET, { expiresIn: '1h' });`,
  },
  {
    id: "KR-V08",
    name: "SQL Injection via Concatenation",
    category: "injection",
    severity: "critical",
    layer: "Logic",
    cwe: "CWE-89",
    owasp: "A03:2021",
    description: "User input directly interpolated or concatenated into raw SQL query strings.",
    detection: "Taint tracking from request parameter variables into SQL execution sinks without parameterized placeholders.",
    vulnerableCode: `// Raw string template in SQL query
const query = \`SELECT * FROM users WHERE email = '\${req.query.email}'\`;
const result = await db.raw(query);`,
    fixedCode: `// Parameterized query using placeholders
const query = 'SELECT * FROM users WHERE email = $1';
const result = await db.query(query, [req.query.email]);`,
  },
  {
    id: "KR-V09",
    name: "Command Injection via Child Process",
    category: "injection",
    severity: "critical",
    layer: "Logic",
    cwe: "CWE-78",
    owasp: "A03:2021",
    description: "Untrusted input passed directly to system shell execution utilities like `exec`.",
    detection: "Traces shell invocation functions receiving dynamic user request parameters without sanitization.",
    vulnerableCode: `// Executes system shell with unvalidated filename
exec(\`convert \${req.body.filename} output.png\`, callback);`,
    fixedCode: `// Use safe argument vector without invoking system shell
execFile('convert', [req.body.filename, 'output.png'], callback);`,
  },
  {
    id: "KR-V10",
    name: "Permissive CORS with Credentials",
    category: "config",
    severity: "medium",
    layer: "Static",
    cwe: "CWE-942",
    owasp: "A05:2021",
    description: "Cross-Origin Resource Sharing configured with wildcard `*` while credentials mode is enabled.",
    detection: "Static config inspection verifies CORS middleware options for origin reflection and credentials flag.",
    vulnerableCode: `// Reflects arbitrary origin with credentials allowed
app.use(cors({ origin: true, credentials: true }));`,
    fixedCode: `// Explicit origin allowlist
app.use(cors({ origin: ['https://app.example.com'], credentials: true }));`,
  },
  {
    id: "KR-V11",
    name: "Debug Mode and Verbose Errors in Production",
    category: "config",
    severity: "medium",
    layer: "Static",
    cwe: "CWE-209",
    owasp: "A05:2021",
    description: "Application debug settings left enabled or raw stack traces exposed to client responses.",
    detection: "Checks configuration files for hardcoded debug flags (`DEBUG=True`) and error middleware sending stack traces.",
    vulnerableCode: `// Exposing full error stack in API response
app.use((err, req, res, next) => {
  res.status(500).json({ message: err.message, stack: err.stack });
});`,
    fixedCode: `// Generic error message without internal stack trace
app.use((err, req, res, next) => {
  logger.error(err);
  res.status(500).json({ error: "Internal server error" });
});`,
  },
  {
    id: "KR-V12",
    name: "Unvalidated Redirects",
    category: "access_control",
    severity: "low",
    layer: "Logic",
    cwe: "CWE-601",
    owasp: "A01:2021",
    description: "Endpoints redirecting users to external URLs specified directly in query parameters.",
    detection: "Identifies redirect functions passing unvalidated URL parameters without host validation.",
    vulnerableCode: `// Redirects to any user-supplied URL
app.get('/login-callback', (req, res) => {
  res.redirect(req.query.returnTo);
});`,
    fixedCode: `// Validate return URL against relative path or allowlist
app.get('/login-callback', (req, res) => {
  const safePath = req.query.returnTo?.startsWith('/') ? req.query.returnTo : '/dashboard';
  res.redirect(safePath);
});`,
  },
  {
    id: "KR-V13",
    name: "Missing Rate Limiting on Auth Routes",
    category: "config",
    severity: "low",
    layer: "Static",
    cwe: "CWE-307",
    owasp: "A07:2021",
    description: "Authentication and credential-handling endpoints lacking rate limiters or brute-force protections.",
    detection: "Static route analysis identifies `/login`, `/auth`, or `/reset-password` routes with no throttling middleware.",
    vulnerableCode: `// Login endpoint with zero rate limiting
app.post('/api/login', async (req, res) => {
  const user = await verifyCredentials(req.body.email, req.body.password);
  res.json({ token: user.token });
});`,
    fixedCode: `// Rate limit applied to login endpoint
app.post('/api/login', authRateLimiter, async (req, res) => {
  const user = await verifyCredentials(req.body.email, req.body.password);
  res.json({ token: user.token });
});`,
  },
];
