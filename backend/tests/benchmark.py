"""Concurrent latency and QPS benchmark for core TalentPulse API endpoints."""

import argparse
import asyncio
import math
import statistics
import time
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class BenchmarkTarget:
    name: str
    method: str
    path: str
    json_body: dict | None = None


TARGETS = (
    BenchmarkTarget("健康探针 GET /api/health", "GET", "/api/health"),
    BenchmarkTarget("员工分页 GET /api/employees", "GET", "/api/employees?page=1&page_size=20"),
    BenchmarkTarget("BI驾驶舱 GET /api/dashboard/overview", "GET", "/api/dashboard/overview"),
    BenchmarkTarget(
        "What-If仿真 POST /api/ml/what-if",
        "POST",
        "/api/ml/what-if",
        {
            "employee_id": 1,
            "salary_delta_pct": 15,
            "overtime_delta_hours": -25,
            "project_delta": -1,
            "promotion_reset": True,
            "satisfaction_boost": 0.15,
        },
    ),
)


def percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    rank = max(0, min(len(sorted_values) - 1, math.ceil(pct * len(sorted_values)) - 1))
    return sorted_values[rank]


async def benchmark_endpoint(
    client: httpx.AsyncClient,
    target: BenchmarkTarget,
    headers: dict[str, str],
    total_requests: int,
    concurrency: int,
) -> dict[str, str]:
    semaphore = asyncio.Semaphore(concurrency)
    latencies_ms: list[float] = []
    success_count = 0

    async def one_request() -> None:
        nonlocal success_count
        async with semaphore:
            t0 = time.perf_counter()
            resp = await client.request(
                target.method,
                target.path,
                headers=headers,
                json=target.json_body,
            )
            elapsed = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(elapsed)
            if 200 <= resp.status_code < 300:
                success_count += 1

    # Warmup once before timing
    await client.request(target.method, target.path, headers=headers, json=target.json_body)

    wall_start = time.perf_counter()
    await asyncio.gather(*(one_request() for _ in range(total_requests)))
    wall_elapsed = max(time.perf_counter() - wall_start, 1e-6)

    sorted_ms = sorted(latencies_ms)
    return {
        "endpoint": target.name,
        "requests": str(total_requests),
        "concurrency": str(concurrency),
        "success_rate": f"{success_count / total_requests * 100:.1f}%",
        "avg_ms": f"{statistics.fmean(sorted_ms):.2f}",
        "p50_ms": f"{percentile(sorted_ms, 0.50):.2f}",
        "p95_ms": f"{percentile(sorted_ms, 0.95):.2f}",
        "max_ms": f"{sorted_ms[-1]:.2f}",
        "qps": f"{total_requests / wall_elapsed:.2f}",
    }


async def run_benchmark(
    base_url: str,
    total_requests: int,
    concurrency: int,
    username: str,
    password: str,
) -> list[dict[str, str]]:
    limits = httpx.Limits(max_connections=concurrency + 10, max_keepalive_connections=concurrency)
    async with httpx.AsyncClient(base_url=base_url, timeout=30.0, limits=limits) as client:
        login_resp = await client.post(
            "/api/auth/login",
            json={"username": username, "password": password},
        )
        login_resp.raise_for_status()
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        rows = []
        for target in TARGETS:
            rows.append(
                await benchmark_endpoint(client, target, headers, total_requests, concurrency)
            )
        return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="TalentPulse API 并发性能基准压测工具")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="后端服务地址")
    parser.add_argument("--requests", type=int, default=60, help="每个接口请求总次数")
    parser.add_argument("--concurrency", type=int, default=10, help="并发数")
    parser.add_argument("--username", default="admin", help="管理员账号")
    parser.add_argument("--password", default="Admin@123", help="管理员密码")
    args = parser.parse_args()

    results = asyncio.run(
        run_benchmark(
            args.base_url,
            max(1, args.requests),
            max(1, args.concurrency),
            args.username,
            args.password,
        )
    )

    print("| 接口名称 | 请求数 | 并发数 | 成功率 | 平均RT(ms) | P50(ms) | P95(ms) | 最大RT(ms) | QPS(req/s) |")
    print("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in results:
        print(
            f"| {row['endpoint']} | {row['requests']} | {row['concurrency']} | "
            f"{row['success_rate']} | {row['avg_ms']} | {row['p50_ms']} | "
            f"{row['p95_ms']} | {row['max_ms']} | {row['qps']} |"
        )


if __name__ == "__main__":
    main()
