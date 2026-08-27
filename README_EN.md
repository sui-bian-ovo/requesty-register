# Requesty Register

<p align="center"> <a href="README.md">简体中文</a> | English </p>

This is a script project for automatically registering [Requesty](https://app.requesty.ai/) accounts and obtaining API Keys.

The program creates isolated browser environments through the BitBrowser local API, opens the Requesty registration page, uses temporary email addresses to receive verification codes, creates an API Key after email verification, and appends the email address, password, and API Key to `data.txt`.

## Highlights

Built on the latest version of [DrissionPage](https://www.drissionpage.cn/), taking advantage of its support for `iframe` and `shadow` elements to make automated Cloudflare challenge handling possible. Registration, email receiving, verification, API Key creation, and result storage are all completed automatically by the code.

## Requirements

- Python 3.12+
- BitBrowser installed and running
- BitBrowser local API accessible at `http://127.0.0.1:54345`
- A supported temporary email service. Currently, `mailnest` is supported.

Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

On the first run, if `cfg.yaml` does not exist in the project root directory, the program will automatically copy `cfg.example.yaml` to `cfg.yaml` and then exit. You need to edit `cfg.yaml` before running the program again.

Example configuration:

```yaml
email:
  provider_name: mailnest

  # https://mailnest.top/
  mailnest:
    project_code: 'requesty001'
    api_key: ''

# To use a proxy, configure proxy.py and run proxy.py first
use_proxy: false
proxy_backend_port: 5000
timeout: 60
max_workers: 3
```

Configuration fields:

- `email.provider_name`: Email service provider name. Currently, use `mailnest`.
- `email.mailnest.project_code`: MailNest project code.
- `email.mailnest.api_key`: MailNest API Key. This field is required. Get it from <https://mailnest.top/>.
- `use_proxy`: Whether to configure a dynamic proxy for the BitBrowser browser environment.
- `proxy_backend_port`: Port of the local proxy retrieval service provided by `proxy.py`.
- `timeout`: Timeout for a single waiting process, in seconds.
- `max_workers`: Number of concurrent registration tasks. A larger value opens more browser windows simultaneously and requires more system resources, as well as higher capacity from BitBrowser, the email service, and the proxy service.

## Proxy Configuration

If `use_proxy: false` is set in `cfg.yaml`, the program will not configure a proxy for BitBrowser, and you can run the main program directly.

If `use_proxy: true`, you need to configure and start `proxy.py` first. The main program will set BitBrowser's dynamic proxy URL to:

```text
http://127.0.0.1:{proxy_backend_port}/get-proxy
```

This means that whenever BitBrowser needs a proxy, it will request the `/get-proxy` endpoint provided by the local `proxy.py` service. This endpoint must return a single proxy address as plain text, for example:

```text
127.0.0.1:7899
```

The current `proxy.py` example returns a local HTTP proxy by default:

```python
@app.route("/get-proxy", methods=["GET"])
def get_proxy():
    # ip = requests.get('http://proxy-extract-url').text
    ip = '127.0.0.1:7899'
    return ip, 200, {
        "Content-Type": "text/plain"
    }
```

If you use a purchased dynamic proxy service, you can modify the example in `proxy.py` to request the proxy provider's extraction URL and return only one proxy address that BitBrowser can recognize:

```python
@app.route("/get-proxy", methods=["GET"])
def get_proxy():
    ip = requests.get('http://proxy-extract-url').text.strip()
    return ip, 200, {
        "Content-Type": "text/plain"
    }
```

Start the proxy backend:

```bash
python proxy.py
```

Keep `proxy.py` running, then open another terminal and run the main program.

The current code uses `http` proxies by default. If you use another proxy type, you also need to modify `proxyType` in `register.py`.

## Usage

Run the following command in the project root directory:

```bash
python main.py
```

The program will start multiple registration tasks according to `max_workers`.

Each task will create a BitBrowser browser profile, launch the browser, obtain a temporary email address, open the Requesty registration page, handle the Cloudflare challenge, read the email verification code, create an API Key, and append one line to `data.txt` after successful registration:

```text
email@example.com----password----api_key
```

The `password` is the part of the email address before `@`.

## Stopping the Program

The program supports graceful shutdown with `Ctrl+C`.

After pressing `Ctrl+C`, the main thread will stop creating new registration tasks and wait for the currently submitted tasks to finish. When each task ends, the program will attempt to close and delete the corresponding BitBrowser browser profile to avoid leaving unused browser windows or profiles behind.

Do not forcibly close the terminal or terminate the Python process unless the program has become unresponsive. A forced shutdown may leave active browser windows or BitBrowser profiles that have not been cleaned up properly.