# OpsAPI Gateway Endpoint Checker

A simple CLI tool to check whether your service's endpoints are registered in the [OpsAPI Gateway](https://space.shopee.io/ops/apigateway/endpoint).

Instead of manually searching the UI one by one, this script fetches all registered endpoints from the platform and matches them against your own list — giving you a clear ✅ / ❌ report in seconds.

---

## Quickstart

### 1. Clone and install dependencies

```bash
git clone https://github.com/<your-username>/opsgw-checker.git
cd opsgw-checker
pip install -r requirements.txt
```

### 2. Prepare your endpoint list

Copy the example config and fill in your own endpoints:

```bash
cp endpoints.example.json endpoints.json
```

Edit `endpoints.json`:

```json
[
  {
    "product": "My Service",
    "method": "GET",
    "url": "/apis/my-service/v1/some/endpoint",
    "token_type": "With Origin Token"
  },
  {
    "product": "My Service",
    "method": "POST",
    "url": "/apis/my-service/v1/another/endpoint",
    "token_type": "No Origin Token"
  }
]
```

| Field        | Required | Description                                              |
|--------------|----------|----------------------------------------------------------|
| `product`    | ✅       | Human-readable service/product name                      |
| `method`     | ✅       | HTTP method (`GET`, `POST`, etc.) or `""` if unknown     |
| `url`        | ✅       | Endpoint path. Supports `%s` as a placeholder for params |
| `token_type` | optional | e.g. `"With Origin Token"`, `"No Origin Token"`         |

### 3. Get your Bearer token

1. Open [space.shopee.io](https://space.shopee.io) in your browser
2. Press **F12** → Network tab
3. Refresh the page and click any request
4. Copy the `Authorization: Bearer <token>` value from Request Headers

### 4. Run the script

```bash
TOKEN="your_bearer_token_here"
python check_endpoints.py --token $TOKEN
```

Results are printed to the terminal and saved to `check_results.json`.

---

## Options

```
--token      Bearer token from space.shopee.io          (required)
--config     Path to endpoints JSON file                 (default: endpoints.json)
--output     Path to save results JSON                   (default: check_results.json)
--base-url   OpsAPI Gateway base URL                     (default: https://space.shopee.io/apis/opsgw/v1/endpoint_metadata)
```

**Example with custom paths:**

```bash
python check_endpoints.py \
  --token $TOKEN \
  --config my_service_endpoints.json \
  --output my_results.json
```

---

## Sample Output

```
Fetching registered endpoints from OpsAPI Gateway...
  Page 1: 200 items (total: 5058)
  ...
Total unique URLs collected: 4104

=================================================================
✅  REGISTERED in OpsAPI Gateway (2/5)
=================================================================
  [My Service] POST   /apis/my-service/v1/create
  [My Service] GET    /apis/my-service/v1/list

=================================================================
❌  NOT REGISTERED in OpsAPI Gateway (3/5)
=================================================================
  [My Service] GET    /apis/my-service/v1/delete
  [Other Svc]  POST   /apis/other/v1/update
  [Other Svc]  GET    /v1/resource/get

Summary: 2 registered, 3 not registered out of 5 total.
Full results saved to: check_results.json
```

---

## Notes

- Your Bearer token expires periodically — refresh it from the browser if you get a 401 error
- `endpoints.json` and `check_results.json` are excluded from git via `.gitignore` to avoid accidentally committing sensitive endpoint information
- Path templates using `%s` (e.g. `/v1/projects/%s/envs/%s/namespaces`) are matched by prefix
