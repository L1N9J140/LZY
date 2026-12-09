# 美股行情采集

GitHub Actions 在纽约时间工作日 08:15 和 16:35 采集 Yahoo Finance 日线，跳过纽交所休市日。盘前读取上一交易日，盘后读取当日。GitHub 可能延迟执行，程序按实际执行时间选取最近已收盘的交易日。数据过期或任一股票失败时保留上一次成功快照。

修改 watchlist.txt 设置美股代码，每行一个。首次推送到 main 自动运行，也可在 Actions 中手动运行 US daily stock data。仓库需启用 Actions 并允许工作流写入 main。自选股与行情快照在此公开仓库中可见。

运行成功后，在 ChatGPT 中指定本仓库的 data/latest.json，或上传该文件，并提问“请用中文比较各股的趋势与量价表现，并注明行情交易日和数据局限”。文件包含最近 20 根日线、MA5/20/60、MACD(12,26,9) 和 Wilder RSI14。没有盘前盘后逐笔报价。工作流只采集数据，分析在对话中按需进行。

本版本使用 [daily_stock_analysis](https://github.com/ZhuLinsen/daily_stock_analysis/tree/c170cf1fdf4e187b01f6a11aa92bde2d778de99f) 的 RSI 实现和 MIT 许可证。行情部分直接读取 Yahoo Finance 日线接口，无需模型密钥。仅包含美股采集子集。
