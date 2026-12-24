# Browser sign-in · DVSynq AI 1.1.29

**1.1.30 candidate** · For managed networks, save the approved AI proxy and CA file before signing in. Browser authorization uses your browser’s network settings. DVSynq uses its saved settings for the token exchange and refresh. See [Windows validation](PRODUCTION.md).

Open **Settings → AI agent** and choose the target provider. Keep DVSynq running on the same computer as the browser. The app listens only on the local loopback interface. Each new attempt expires after ten minutes for Google, Microsoft and ChatGPT.

| Selection | What the browser does | What you need |
|---|---|---|
| openrouter | Approves a key for OpenRouter | OpenRouter account |
| openai | Authorizes eligible ChatGPT plan requests using the Responses API | ChatGPT account with plan access and consent |
| gemini | Authorizes Gemini requests against a Google Cloud project | Google Desktop OAuth client, project access and enabled API |
| azure | Authorizes Microsoft Entra access for Azure OpenAI | Registered public desktop app, delegated permissions and access to the deployment |
| anthropic, groq, deepseek, mistral, xai, together, perplexity, fireworks, cerebras | Opens the provider's key portal | Generate a key on the website, paste it in DVSynq, test and save |
| ollama, lmstudio, custom | Opens setup instructions | Server URL, loaded model and a server key when required |

**Switch to OpenRouter** selects a different service. Check whether the model is available there and review pricing and data handling before sending anything. Your direct provider account remains separate.

## Google Gemini

1. Enable the Generative Language API for your project. Configure OAuth consent and test users in [Google Cloud](https://console.cloud.google.com/apis/credentials).
2. Create an OAuth client of type **Desktop app** and download its JSON. Treat the file as private. A service account, web application client and API key have different formats.
3. Under **Desktop app registration**, select **Load Google Desktop JSON**. The app reads the client ID, secret and project ID locally. Review the project ID and select **Sign in with Google**.
4. Review Google's Cloud Platform permission. It can extend beyond Gemini. Choose an API key instead if your policies require narrower credentials. The project supplies quota and billing. Confirm the account can use the project.
5. Click **Browse**, select an available model, **Test connection**, then **Save**.

![Google Desktop client setup](images/1.1.24/gemini.jpg)

Optional startup variables are `DVSYNQ_GOOGLE_CLIENT_ID`, `DVSYNQ_GOOGLE_CLIENT_SECRET` and `DVSYNQ_GOOGLE_PROJECT`. See [Google OAuth setup](https://ai.google.dev/gemini-api/docs/oauth).

## Microsoft Entra for Azure OpenAI

1. Register a public desktop application in [Microsoft Entra](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade). Use the mobile and desktop redirect URI `http://localhost/oauth/azure/callback`. DVSynq adds a temporary port. No client secret is used.
2. Enter the application client ID and tenant ID or domain. The default tenant is `organizations`. The app requests `offline_access` and `https://ai.azure.com/.default`. Ensure delegated consent and Azure role assignments permit inference.
3. Under Advanced use `https://RESOURCE.openai.azure.com/openai/v1` with your resource name. Use the deployment name for Model. Select **Sign in with Microsoft**, test and save.

![Microsoft desktop client settings](images/1.1.24/azure.jpg)

Optional variables are `DVSYNQ_AZURE_CLIENT_ID` and `DVSYNQ_AZURE_TENANT`. See [Microsoft endpoint guidance](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/switching-endpoints).

## ChatGPT and OpenAI

**1.1.31** · Earlier builds were rejected by OpenAI with "Invalid authorize request" (`ext_agent_host_id`). 1.1.31 sends the host identifier as `urn:uuid:…` and returns to `http://127.0.0.1:<port>/auth/callback`, as OpenAI's guide for open-source apps requires. Plan usage needs an eligible ChatGPT Plus or Pro account; an API key works without browser sign-in.

Choose **Continue with ChatGPT** and approve plan access if available. An identity-only grant cannot run models. A saved registration can be selected again or you can add another. Check the active label before browsing models. If your account lacks access, use an OpenAI API key with API billing.

![ChatGPT browser sign-in](images/1.1.24/openai.jpg)

ChatGPT plan requests use the public streaming Responses API with storage disabled. Tool calls pass through DVSynq's existing approval checks. See [OpenAI's open-source sign-in guide](https://developers.openai.com/siwc/token-sharing-open-source).

## Session management and recovery

- Authorization stores the session immediately. Save selects the provider and model. Start a new conversation before sending prompts under a different account.
- A connected session takes precedence over saved keys. **Sign out** removes local session tokens. Existing saved or environment keys can then apply. For OpenRouter, **Clear** removes the saved key.
- Google and Microsoft consent can be removed from the provider account. ChatGPT sign-out attempts remote revocation and retains the registration label and client ID for reauthorization.
- Windows uses DPAPI for browser credentials. Development builds on other systems use owner-only local files. Keep the data folder private. Configuration exports exclude browser sessions.
- If the browser cannot return to the app, check that it runs on the same PC. Restart the flow after a timeout. For HTTP 403, check project, tenant, permissions and model availability. An approved sign-in alone does not guarantee quota or inference access.

[Return to the full user guide](USER_GUIDE.md)
