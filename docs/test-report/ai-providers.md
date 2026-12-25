# AI providers

[Test report](README.md) · 6 test cases

## TC-299 Provider matrix: 16 providers, Test connection + auth headers

**✅ Passed** · 0.9 s

**Steps**

1. Choose each of the 16 providers
2. Press Test connection
3. Check address and sign-in header

**Checked results**

- ✅ openrouter: Test connection OK, correct protocol + auth header
- ✅ openai: Test connection OK, correct protocol + auth header
- ✅ groq: Test connection OK, correct protocol + auth header
- ✅ deepseek: Test connection OK, correct protocol + auth header
- ✅ mistral: Test connection OK, correct protocol + auth header
- ✅ gemini: Test connection OK, correct protocol + auth header
- ✅ xai: Test connection OK, correct protocol + auth header
- ✅ together: Test connection OK, correct protocol + auth header
- ✅ perplexity: Test connection OK, correct protocol + auth header
- ✅ fireworks: Test connection OK, correct protocol + auth header
- ✅ cerebras: Test connection OK, correct protocol + auth header
- ✅ azure: Test connection OK, correct protocol + auth header
- ✅ ollama: Test connection OK, correct protocol + auth header
- ✅ lmstudio: Test connection OK, correct protocol + auth header
- ✅ anthropic: Test connection OK, correct protocol + auth header
- ✅ custom: Test connection OK, correct protocol + auth header
- ✅ all 16 providers listed in Settings

![TC-299: Provider matrix: 16 providers, Test connection + auth headers](images/tc-299.webp)

## TC-300 Settings: AI providers + OpenRouter sign-in

**✅ Passed** · 0.4 s

**Steps**

1. Open Settings > AI agent
2. Choose providers
3. Start the OpenRouter sign-in

**Checked results**

- ✅ 16 AI providers listed
- ✅ Sign in with OpenRouter button present

![TC-300: Settings: AI providers + OpenRouter sign-in](images/tc-300.webp)

## TC-301 AI settings: provider list and browser sign-in

**✅ Passed** · 1.1 s

**Steps**

1. Look at the provider list
2. Start and cancel a browser sign-in

**Checked results**

- ✅ provider list has 16 providers
- ✅ OpenRouter offers browser sign-in

![TC-301: AI settings: provider list and browser sign-in](images/tc-301.webp)

## TC-302 Custom AI APIs and locally running AI (find, test, use)

**✅ Passed** · 5.1 s

**Steps**

1. Find a local AI server
2. Add a custom API
3. Test it
4. Use it in the chat

**Checked results**

- ✅ Find local AI: GPT4All on port 4891 found with its models
- ✅ Use this: the local server is saved and selected as the provider
- ✅ shown as a local model server, URL from the custom API
- ✅ Test connection works against the local server
- ✅ run finished
- ✅ Brain answered through the local server
- ✅ request went to the local port without any key
- ✅ status bar names the local server
- ✅ custom API: Test connection with a named key header
- ✅ key sent in X-Gateway-Key, extra header X-Tenant, no Bearer
- ✅ Save and use: gateway selected; both custom APIs listed with the built-in providers
- ✅ key kept in the vault, not in settings.json
- ✅ run finished
- ✅ Brain answered through the gateway

![TC-302: Custom AI APIs and locally running AI (find, test, use)](images/tc-302.webp)

## TC-303 Custom AI API with company browser sign-in (SSO)

**✅ Passed** · 4.2 s

**Steps**

1. Add an API with company sign-in
2. Sign in in the browser
3. Ask a question

**Checked results**

- ✅ Credentials: browser sign-in shows the SSO fields and hides the API key
- ✅ Sign in: browser round trip with PKCE on the registered redirect port
- ✅ dialog shows the signed-in user
- ✅ Company AI selected; key box explains browser sign-in
- ✅ run finished
- ✅ Brain answered with the signed-in token as Bearer
- ✅ tokens kept out of the settings file

![TC-303: Custom AI API with company browser sign-in (SSO)](images/tc-303.webp)

## TC-304 AI settings: own API, model list, clear key

**✅ Passed** · 1.6 s

**Steps**

1. Add an API
2. Browse its models
3. Save
4. Delete it
5. Clear a saved key

**Checked results**

- ✅ Browse lists the models of the server
- ✅ a click takes the model
- ✅ the API is saved, the provider in use stays
- ✅ its key is encrypted on disk
- ✅ Delete removes it
- ✅ a key is saved
- ✅ Clear key removes the saved key
- ✅ Browse models lists the server's models
- ✅ the search box and Enter take the model

![TC-304: AI settings: own API, model list, clear key](images/tc-304.webp)
