import asyncio, sys, random, string, datetime, aiofiles, time, os, fake_useragent, faker
from curl_cffi.requests import AsyncSession
from loguru import logger
from typing import Optional, Dict
from dataclasses import dataclass
from patchright.async_api import async_playwright, Page, BrowserContext
from logmagix import Logger, Loader
from colorama import Fore, Style

# 重试配置
MAX_RETRIES = 3  # 重试次数
RETRY_DELAY = 3  # 重试延迟

# 项目配置参数
INVITE_CODE = "NODEDFD031487C3F"  # 邀请码
NSTPROXY_CHANNEL = "E7A88D6D72C29DE7"  # 代理通道
NSTPROXY_PASSWORD = "B0Ee7rkR"  # 代理密码
RECAPTCHA_KEY = "CAP-625C1DB61BABA8F7744013CE0A88E72C"  # capsolver 的key
TURNSTILE_SITEKEY = "0x4AAAAAAA4zgfgCoYChIZf4"  # Turnstile 验证码的 sitekey

# 并发配置
CONCURRENT_TASKS = 1  # 同时运行的任务数量


logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<g>{time:HH:mm:ss:SSS}</g> | <level>{message}</level>",
)


@dataclass
class TurnstileResult:
    turnstile_value: Optional[str]
    elapsed_time_seconds: float
    status: str
    reason: Optional[str] = None


class AsyncTurnstileSolver:
    HTML_TEMPLATE = """
    <!DOCTYPE html>
    <html lang="en">
      <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Turnstile Solver</title>
        <script
          src="https://challenges.cloudflare.com/turnstile/v0/api.js?onload=onloadTurnstileCallback"
          async=""
          defer=""
        ></script>
      </head>
      <body>
        <!-- cf turnstile -->
      </body>
    </html>
    """

    def __init__(self, debug: bool = False):
        self.debug = debug
        self.log = Logger()
        self.loader = Loader(desc="Solving captcha...", timeout=0.05)
        self.browser_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-background-networking",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--window-position=2000,2000",
        ]

    async def _setup_page(
        self, context: BrowserContext, url: str, sitekey: str
    ) -> Page:
        """Set up the page with Turnstile widget."""
        page = await context.new_page()
        url_with_slash = url + "/" if not url.endswith("/") else url

        if self.debug:
            self.log.debug(f"Navigating to URL: {url_with_slash}")

        turnstile_div = f'<div class="cf-turnstile" data-sitekey="{sitekey}"></div>'
        page_data = self.HTML_TEMPLATE.replace("<!-- cf turnstile -->", turnstile_div)

        await page.route(
            url_with_slash, lambda route: route.fulfill(body=page_data, status=200)
        )
        await page.goto(url_with_slash)

        if self.debug:
            self.log.debug("Getting window dimensions.")
        page.window_width = await page.evaluate("window.innerWidth")
        page.window_height = await page.evaluate("window.innerHeight")

        return page

    async def _get_turnstile_response(
        self, page: Page, max_attempts: int = 10
    ) -> Optional[str]:
        """Attempt to retrieve Turnstile response."""
        attempts = 0

        if self.debug:
            self.log.debug("Starting Turnstile response retrieval loop.")

        while attempts < max_attempts:
            turnstile_check = await page.eval_on_selector(
                "[name=cf-turnstile-response]", "el => el.value"
            )

            if turnstile_check == "":
                if self.debug:
                    self.log.debug(
                        f"Attempt {attempts + 1}: No Turnstile response yet."
                    )

                await page.evaluate(
                    "document.querySelector('.cf-turnstile').style.width = '70px'"
                )
                await page.click(".cf-turnstile")
                await asyncio.sleep(0.5)
                attempts += 1
            else:
                turnstile_element = await page.query_selector(
                    "[name=cf-turnstile-response]"
                )
                if turnstile_element:
                    value = await turnstile_element.get_attribute("value")
                    if self.debug:
                        self.log.debug(f"Turnstile response received: {value}")
                    return value
                break

        return None

    async def solve(
        self, url: str, sitekey: str, headless: bool = False
    ) -> TurnstileResult:
        """
        Solve the Turnstile challenge and return the result.

        Args:
            url: The URL where the Turnstile challenge is hosted
            sitekey: The Turnstile sitekey
            headless: Whether to run the browser in headless mode

        Returns:
            TurnstileResult object containing the solution details
        """
        self.loader.start()
        start_time = time.time()

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                headless=headless, args=self.browser_args
            )
            context = await browser.new_context()

            try:
                page = await self._setup_page(context, url, sitekey)
                turnstile_value = await self._get_turnstile_response(page)

                elapsed_time = round(time.time() - start_time, 3)

                if not turnstile_value:
                    result = TurnstileResult(
                        turnstile_value=None,
                        elapsed_time_seconds=elapsed_time,
                        status="failure",
                        reason="Max attempts reached without token retrieval",
                    )
                    self.log.failure("Failed to retrieve Turnstile value.")
                else:
                    result = TurnstileResult(
                        turnstile_value=turnstile_value,
                        elapsed_time_seconds=elapsed_time,
                        status="success",
                    )

                    self.log.message(
                        "Cloudflare",
                        f"Successfully solved captcha: {turnstile_value[:45]}...",
                        start=start_time,
                        end=time.time(),
                    )

            finally:
                await context.close()
                await browser.close()
                self.loader.stop()

                if self.debug:
                    self.log.debug(
                        f"Elapsed time: {result.elapsed_time_seconds} seconds"
                    )
                    self.log.debug("Browser closed. Returning result.")

        return result


class zxc:
    def __init__(
        self,
        key: Optional[str] = None,
        email_username: Optional[str] = None,
        email_password: Optional[str] = None,
        proxy: Optional[str] = None,
        invite_code: Optional[str] = None,
        nstproxy_Channel: Optional[str] = None,
        nstproxy_Password: Optional[str] = None,
        index: Optional[int] = None,
        token: Optional[str] = None,
        recaptcha_key: Optional[str] = None,
    ):
        # if not key:
        #     raise ValueError("Private key is required")
        # if "|" in key:
        #     self.key = key.split("|")[0]
        #     self.token = key.split("|")[1]
        # else:
        #     self.key = key
        #     self.token = None
        if token:
            self.token = token
            self.headers = {
                "User-Agent": fake_useragent.UserAgent().random,
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.token}",
            }
        else:
            self.token = None
            self.headers = {
                "User-Agent": fake_useragent.UserAgent().random,
                "Content-Type": "application/json",
            }

        if proxy:
            proxies = {"http": proxy, "https": proxy}
        elif nstproxy_Channel and nstproxy_Password:
            session = "".join(
                random.choices(string.digits + string.ascii_letters, k=10)
            )
            nstproxy = f"http://{nstproxy_Channel}-residential-country_ANY-r_5m-s_{session}:{nstproxy_Password}@gw-eu.nstproxy.io:24125"
            proxies = {"http": nstproxy, "https": nstproxy}
        else:
            proxies = None
        self.recaptcha = AsyncTurnstileSolver()
        self.http = AsyncSession(
            timeout=120,
            headers=self.headers,
            impersonate="chrome120",
            proxies=proxies,
        )

        self.invite_code = invite_code
        self.index = index
        self.email_username = email_username
        self.email_password = email_password

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def close(self):
        await self.http.close()

    async def daily_claim(self) -> bool:
        for retry in range(MAX_RETRIES):
            try:
                res = await self.http.get("https://nodego.ai/api/daily-earnings")

                if res.status_code in [200, 201]:
                    logger.success(f"[{self.index}] 每日签到成功")
                    return True
                else:
                    logger.error(f"[{self.index}] 每日签到失败: {res.text}")
                    if retry < MAX_RETRIES - 1:
                        await asyncio.sleep(RETRY_DELAY)
                    else:
                        return False

            except Exception as e:
                if retry < MAX_RETRIES - 1:
                    logger.warning(
                        f"[{self.index}] 每日签到异常, 重试 {retry + 1}/{MAX_RETRIES}: {str(e)}"
                    )
                    await asyncio.sleep(RETRY_DELAY)
                else:
                    logger.error(
                        f"[{self.index}] 每日签到失败, 已重试{MAX_RETRIES}次: {str(e)}"
                    )
                    return False
        return False

    TASKS_INFO = {
        "T001": "Verify Email ✅",
        "T005": "Follow Twitter ✅",
        "T006": "Rate us ✅",
        "T009": "Join Discord ✅",
        "T011": "share Refer ✅",
        "T012": "Retweet ✅",
        "T014": "Comment ✅",
        "T100": "Invite 1 friend ✅",
        "T101": "Invite 3 friends ✅",
        "T102": "Invite 5 friends ✅",
        "T103": "Invite 10 Friends ✅",
    }

    async def complete_tasks(self) -> bool:
        for task_id, task_desc in self.TASKS_INFO.items():
            task_success = False
            for attempt in range(MAX_RETRIES):
                try:
                    res = await self.http.post(
                        "https://nodego.ai/api/user/task",
                        json={"taskId": task_id},
                    )

                    if res.status_code in [200, 201]:
                        logger.success(f"[{self.index}] {task_id} -> {task_desc}")
                        task_success = True
                        break
                    else:
                        if "Bad Request" in res.text:
                            logger.error(
                                f"[{self.index}] 任务id {task_id} 失败: {res.text}"
                            )
                            break
                        else:
                            logger.error(
                                f"[{self.index}] 任务id {task_id} 失败: {res.text}"
                            )
                        if attempt < MAX_RETRIES - 1:
                            await asyncio.sleep(RETRY_DELAY)

                except Exception as e:
                    if attempt < MAX_RETRIES - 1:
                        logger.warning(
                            f"[{self.index}] 任务id {task_id} 异常, 重试 {attempt + 1}/{MAX_RETRIES}: {str(e)}"
                        )
                        await asyncio.sleep(RETRY_DELAY)
                    else:
                        logger.error(
                            f"[{self.index}] 任务id {task_id} 失败, 已重试{MAX_RETRIES}次: {str(e)}"
                        )
                        break

            if not task_success:
                logger.error(f"[{self.index}] 任务id {task_id} 无法完成")

        logger.success(f"[{self.index}] 所有任务完成成功")
        return True

    async def register(self) -> bool:
        Turnstile = await self.recaptcha.solve(
            url="https://app.nodego.ai",
            sitekey=TURNSTILE_SITEKEY,
            headless=False,
        )
        if Turnstile:
            if Turnstile.status == "success":
                Turnstile_token = Turnstile.turnstile_value
            else:
                Turnstile_token = None
        else:
            Turnstile_token = None
        if not Turnstile_token:
            logger.error(
                f"[{self.index}] {self.email_username} 获取Turnstile_token失败"
            )
            return False
        for retry in range(MAX_RETRIES):
            try:
                data_json = {
                    "username": faker.Faker().user_name(),
                    "email": self.email_username,
                    "password": self.email_password,
                    "refBy": self.invite_code,
                    "captcha": Turnstile_token,
                }
                res = await self.http.post(
                    f"https://nodego.ai/api/auth/register",
                    json=data_json,
                )
                if res.status_code == 200 or res.status_code == 201:
                    res_data = res.json()
                    access_token = res_data.get("metadata", {}).get("accessToken")
                    if access_token:
                        # 保存token到文件
                        async with aiofiles.open(
                            os.path.join(os.path.dirname(__file__), "accessToken.txt"),
                            "a",
                            encoding="utf-8",
                        ) as f:
                            await f.write(f"{access_token}\n")
                        logger.success(f"[{self.index}] 注册成功，token已保存")
                        self.http.headers["Authorization"] = f"Bearer {access_token}"
                        # 保存用户信息到refer.txt
                        me_res = await self.http.get("https://nodego.ai/api/user/me")
                        if me_res.status_code == 200 or me_res.status_code == 201:
                            async with aiofiles.open(
                                os.path.join(os.path.dirname(__file__), "refer.txt"),
                                "a",
                                encoding="utf-8",
                            ) as f:
                                await f.write(f"{me_res.text}\n")
                            logger.success(f"[{self.index}] 用户信息已保存")
                        await self.request_verify_email()
                    else:
                        logger.error(f"[{self.index}] 注册成功但未获取到token")
                    return True
                elif res.status_code == 429:
                    logger.error(f"[{self.index}] 注册请求过于频繁 {res.text}")
                    return False
                else:
                    if "Email already exists" in res.text:
                        logger.error(f"[{self.index}] 邮箱已存在")
                        return True
                    else:
                        logger.error(
                            f"[{self.index}] 注册失败: HTTP {res.status_code} {res.text}"
                        )
                    if retry < MAX_RETRIES - 1:
                        await asyncio.sleep(RETRY_DELAY)
                    else:
                        return False

            except Exception as e:
                if retry < MAX_RETRIES - 1:
                    logger.warning(
                        f"[{self.index}] 注册异常, 重试 {retry + 1}/{MAX_RETRIES}: {str(e)}"
                    )
                    await asyncio.sleep(RETRY_DELAY)
                else:
                    logger.error(
                        f"[{self.index}] 注册失败, 已重试{MAX_RETRIES}次: {str(e)}"
                    )
                    return False
        return False

    async def request_verify_email(self) -> bool:
        for retry in range(MAX_RETRIES):
            try:
                data_json = {
                    "email": self.email_username,
                }
                res = await self.http.post(
                    "https://nodego.ai/api/auth/request-verify-email",
                    json=data_json,
                )
                if res.status_code in [200, 201]:
                    logger.success(f"[{self.index}] 请求验证邮件成功")
                    return True
                else:
                    logger.error(f"[{self.index}] 请求验证邮件失败: {res.text}")
                    if retry < MAX_RETRIES - 1:
                        await asyncio.sleep(RETRY_DELAY)
                    else:
                        return False

            except Exception as e:
                if retry < MAX_RETRIES - 1:
                    logger.warning(
                        f"[{self.index}] 每日签到异常, 重试 {retry + 1}/{MAX_RETRIES}: {str(e)}"
                    )
                    await asyncio.sleep(RETRY_DELAY)
                else:
                    logger.error(
                        f"[{self.index}] 每日签到失败, 已重试{MAX_RETRIES}次: {str(e)}"
                    )
                    return False
        return False


async def read_file(file_path: str) -> list[str]:
    if not os.path.exists(file_path):
        logger.error(f"文件不存在: {file_path}")
        return []
    keys = []
    try:
        async with aiofiles.open(file_path, "r") as file:
            async for line in file:
                key = line.strip()
                if key:  # 忽略空行
                    keys.append(key)
        return keys
    except Exception as e:
        logger.error(f"读取文件失败: {str(e)}")
        return []


def print_menu():
    print(
        Fore.GREEN
        + """
╔════════════════════════════════════╗
║           NodeGo 自动化工具        ║
╠════════════════════════════════════╣
║ 1. 注册新账号                      ║
║ 2. 运行每日任务                    ║
║ 0. 退出程序                        ║
╚════════════════════════════════════╝
    """
        + Style.RESET_ALL
    )


def print_proxy_menu():
    print(
        Fore.CYAN
        + """
╔════════════════════════════════════╗
║           代理选择菜单             ║
╠════════════════════════════════════╣
║ 1. 使用本地代理列表                ║
║ 2. 使用动态代理                    ║
╚════════════════════════════════════╝
    """
        + Style.RESET_ALL
    )


async def get_proxy_config():
    while True:
        print_proxy_menu()
        proxy_choice = input(Fore.CYAN + "请选择代理模式 (1-2): " + Style.RESET_ALL)

        if proxy_choice == "1":
            # 使用本地代理
            proxy_file = os.path.join(os.path.dirname(__file__), "proxy.txt")
            proxys = await read_file(proxy_file)
            if not proxys:
                logger.error("未找到有效的本地proxy配置")
                return None
            return {"type": "local", "proxys": proxys}

        elif proxy_choice == "2":
            # 使用动态代理
            return {
                "type": "dynamic",
                "channel": NSTPROXY_CHANNEL,
                "password": NSTPROXY_PASSWORD,
            }

        else:
            logger.error("无效的选择，请重新输入")
            await asyncio.sleep(1)


async def register_accounts() -> None:
    try:
        # 获取代理配置
        proxy_config = await get_proxy_config()
        if not proxy_config:
            return

        # 读取账号配置
        accounts_file = os.path.join(os.path.dirname(__file__), "accounts.txt")
        accounts = await read_file(accounts_file)
        if not accounts:
            logger.error("未找到有效的accounts配置")
            return

        semaphore = CONCURRENT_TASKS
        sem = asyncio.Semaphore(semaphore)

        async def process_register(sem, account, index):
            async with sem:
                while True:
                    try:
                        email, password = account.split(":", 1)

                        # 根据代理配置设置代理
                        if proxy_config["type"] == "local":
                            proxy = proxy_config["proxys"][
                                index % len(proxy_config["proxys"])
                            ]
                            nstproxy_channel = None
                            nstproxy_password = None
                        else:
                            proxy = None
                            nstproxy_channel = proxy_config["channel"]
                            nstproxy_password = proxy_config["password"]

                        xc = zxc(
                            key=None,  # 注册不需要key，随便填
                            email_username=email,
                            email_password="Qqqq1111..",
                            proxy=proxy,
                            index=index + 1,
                            invite_code=INVITE_CODE,
                            nstproxy_Channel=nstproxy_channel,
                            nstproxy_Password=nstproxy_password,
                            recaptcha_key=RECAPTCHA_KEY,
                        )
                        if await xc.register():
                            logger.success(f"[{index + 1}] 注册成功")
                            break
                    except Exception as e:
                        logger.error(f"[{index + 1}] 注册时发生错误: {str(e)}")

        tasks = []
        if proxy_config["type"] == "local":
            total = min(len(accounts), len(proxy_config["proxys"]))
        else:
            total = len(accounts)

        for index in range(total):
            task = process_register(sem, accounts[index], index)
            tasks.append(task)

        time_start = time.time()
        await asyncio.gather(*tasks)
        time_end = time.time()
        time_cost = datetime.timedelta(seconds=time_end - time_start)
        logger.success(f"所有注册任务执行完成 耗时: {time_cost}")

    except Exception as e:
        logger.error(f"注册过程发生错误: {str(e)}")


async def daily_tasks() -> None:
    retry_count = 0
    max_main_retries = 5

    # 获取代理配置
    proxy_config = await get_proxy_config()
    if not proxy_config:
        return

    while True:
        try:
            # 读取token配置
            token_file = os.path.join(os.path.dirname(__file__), "accessToken.txt")
            tokens = await read_file(token_file)
            if not tokens:
                logger.error("未找到有效的token配置")
                await asyncio.sleep(300)
                continue

            semaphore = CONCURRENT_TASKS
            sem = asyncio.Semaphore(semaphore)

            async def process_daily(sem, token, index):
                async with sem:
                    try:
                        # 根据代理配置设置代理
                        if proxy_config["type"] == "local":
                            proxy = proxy_config["proxys"][
                                index % len(proxy_config["proxys"])
                            ]
                            nstproxy_channel = None
                            nstproxy_password = None
                        else:
                            proxy = None
                            nstproxy_channel = proxy_config["channel"]
                            nstproxy_password = proxy_config["password"]

                        xc = zxc(
                            key=None,  # 签到不需要key，随便填
                            proxy=proxy,
                            index=index + 1,
                            invite_code=INVITE_CODE,
                            nstproxy_Channel=nstproxy_channel,
                            nstproxy_Password=nstproxy_password,
                            recaptcha_key=RECAPTCHA_KEY,
                            token=token,  # 直接使用token
                        )

                        # 1. 完成任务
                        if await xc.complete_tasks():
                            logger.success(f"[{index + 1}] 任务完成成功")

                        # 2. 每日签到
                        if await xc.daily_claim():
                            logger.success(f"[{index + 1}] 每日签到成功")

                    except Exception as e:
                        logger.error(f"[{index + 1}] 处理账号时发生错误: {str(e)}")

            tasks = []
            if proxy_config["type"] == "local":
                total = min(len(tokens), len(proxy_config["proxys"]))
            else:
                total = len(tokens)

            for index in range(total):
                task = process_daily(sem, tokens[index], index)
                tasks.append(task)

            time_start = time.time()
            await asyncio.gather(*tasks)
            time_end = time.time()
            time_cost = datetime.timedelta(seconds=time_end - time_start)
            logger.success(f"所有日常任务执行完成 耗时: {time_cost}")

            next_hour = datetime.datetime.now().replace(
                minute=0, second=0, microsecond=0
            ) + datetime.timedelta(hours=24)
            wait_seconds = (next_hour - datetime.datetime.now()).total_seconds()
            logger.info(f"等待{wait_seconds/3600:.0f}小时后开始下一轮...")
            await asyncio.sleep(wait_seconds)

        except Exception as e:
            retry_count += 1
            if retry_count < max_main_retries:
                logger.warning(
                    f"主循环失败，重试 {retry_count}/{max_main_retries}: {str(e)}"
                )
                await asyncio.sleep(300)
            else:
                logger.error(f"主循环失败，已重试{max_main_retries}次: {str(e)}")
                break


async def main() -> None:
    while True:
        print_menu()
        choice = input(Fore.CYAN + "请选择功能 (0-2): " + Style.RESET_ALL)

        if choice == "1":
            logger.info("开始执行注册任务...")
            await register_accounts()
        elif choice == "2":
            logger.info("开始执行每日任务...")
            await daily_tasks()
        elif choice == "0":
            logger.info("程序退出...")
            break
        else:
            logger.error("无效的选择，请重新输入")
            await asyncio.sleep(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.warning("程序被用户中断")
    except Exception as e:
        logger.error(f"程序异常退出: {str(e)}")
