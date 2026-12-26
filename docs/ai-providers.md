# AI providers

Brain needs one AI provider. Open **Settings → AI agent**.

![AI settings with OpenRouter selected](images/ai-settings.webp)

1. Choose the **Provider**.
2. Sign in with the browser, or enter an API key.
3. Choose **Browse** and select a model. `auto` picks a suitable one.
4. Choose **Test connection**, then **Save**. The test sends one short request, which your provider may charge for.

You do not need AI? [Turn it off](brain.md#turn-ai-off).

## Providers

| Provider | How to connect |
|---|---|
| OpenRouter | Browser sign-in or `OPENROUTER_API_KEY` |
| OpenAI | ChatGPT sign-in (Plus or Pro account) or `OPENAI_API_KEY` |
| Google Gemini | Google sign-in or `GEMINI_API_KEY` |
| Azure OpenAI | Microsoft sign-in or `AZURE_OPENAI_API_KEY`. The model is your deployment name. |
| Anthropic | `ANTHROPIC_API_KEY` |
| Groq, DeepSeek, Mistral, xAI, Together, Perplexity, Fireworks, Cerebras | An API key from the provider. **Open API key portal** takes you there. |
| Ollama, LM Studio | [On your own PC](#ai-on-your-own-pc) |
| Custom | [Any compatible API](#custom-and-company-apis) |

Enter a key in Settings, or set the environment variable shown. Keys are encrypted with Windows DPAPI. Never paste a key into the chat.

Brain works best with models that support tool calling.

## Sign in with your browser

DVSynq listens on your own PC only while you sign in. Use a browser on the same PC.

### ChatGPT

Choose **openai**, then **Continue with ChatGPT**, and approve access to your plan. Without a suitable plan, use an API key.

### Google Gemini

1. In [Google Cloud](https://console.cloud.google.com/apis/credentials), enable the Generative Language API and set up the consent screen.
2. Create an OAuth client of type **Desktop app** and download its JSON file. Keep it private.
3. In DVSynq choose **gemini**, then **Desktop app registration → Load Google Desktop JSON**.
4. Choose **Sign in with Google**. The permission it asks for covers more of Google Cloud than Gemini. Use an API key if your policy requires less.

You can set the same values with `DVSYNQ_GOOGLE_CLIENT_ID`, `DVSYNQ_GOOGLE_CLIENT_SECRET` and `DVSYNQ_GOOGLE_PROJECT`.

### Azure OpenAI

1. In [Microsoft Entra](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade), register a public desktop application with the redirect URI `http://localhost/oauth/azure/callback`.
2. Give the user access to the Azure AI resource, and grant the application delegated permission.
3. In DVSynq choose **azure** and enter the client ID and, if needed, the tenant.
4. Under **Advanced**, set the base URL `https://RESOURCE.openai.azure.com/openai/v1` with your resource name. Enter the deployment name as the model.
5. Choose **Sign in with Microsoft**.

You can set the same values with `DVSYNQ_AZURE_CLIENT_ID` and `DVSYNQ_AZURE_TENANT`.

### Sign out

**Sign out** removes the session from this PC. While you are signed in, the session is used instead of a saved key. You can withdraw the permission in your Google or Microsoft account.

## AI on your own PC

Start your model server and load a model. Then choose **Settings → AI agent → Find local AI**.

![Find local AI found an Ollama server](images/ai-local.webp)

DVSynq checks the usual ports of Ollama, LM Studio, llama.cpp, LocalAI, vLLM, Jan, text-generation-webui, KoboldCpp, GPT4All, Open WebUI, LiteLLM and Xinference. To use another computer, such as a GPU server, enter its name. Only that one host is contacted.

With a model on your own PC, nothing Brain reads leaves it.

## Custom and company APIs

**+ Add custom API** connects any service that speaks the OpenAI or Anthropic format, such as a company AI gateway. You can save as many as you like. They appear in the provider list with a ★.

![A company AI gateway with browser sign-in](images/ai-custom.webp)

| Field | What to enter |
|---|---|
| **Base URL** | The root of the API, for example `https://ai.example.com/v1` |
| **Protocol** | OpenAI-compatible, or Anthropic Messages |
| **Send key as** | Bearer token, `api-key`, `x-api-key`, a header name of your own, or no key |
| **Credentials** | See below |
| **Extra headers** | One per line, for example `X-Tenant: ops` |
| **TLS** | Leave **verify** on. For a company certificate, select its `.pem` file. |

| Credentials | Use it when |
|---|---|
| **API key** | The service gave you a fixed key |
| **Browser sign-in** | Your organisation uses single sign-on (OAuth 2.0 or OpenID Connect). Ask IT for the issuer URL, client ID and the registered redirect URI. |
| **Token printed by a command** | A company command-line tool can print a token. Enter that command. |

After browser sign-in, DVSynq renews the token by itself for as long as the service allows. From a console, use `dvsynq login "Company AI gateway"`.

## Company networks

Under **Advanced**, set your **Proxy** and **CA bundle** and save *before* you sign in. Your browser uses its own network settings, and DVSynq uses these for the token.

## If it does not work

| Symptom | Check |
|---|---|
| HTTP 401 | The key belongs to another provider, or has expired |
| HTTP 402 | The account has no credit |
| HTTP 403 | The account, project or tenant may not use this model |
| HTTP 404 | The base URL or model name |
| Sign-in works, but chat fails | Plan, permissions, and which account you signed in with |
| Empty model list | Type the exact model name |
| The answer stops halfway | Proxy timeout or provider limit |
