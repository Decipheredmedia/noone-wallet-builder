package com.noone.wallet.util

import java.math.BigDecimal
import java.math.RoundingMode
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Shorten a crypto address for display: "0x1234…abcd". */
fun String.shortenAddress(prefixLen: Int = 6, suffixLen: Int = 4): String {
    if (length <= prefixLen + suffixLen) return this
    return "${take(prefixLen)}…${takeLast(suffixLen)}"
}

/** Format a BigDecimal crypto amount to at most [decimals] significant decimal places. */
fun BigDecimal.formatCrypto(decimals: Int = 8, symbol: String = ""): String {
    val formatted = setScale(decimals, RoundingMode.DOWN)
        .stripTrailingZeros()
        .toPlainString()
    return if (symbol.isBlank()) formatted else "$formatted $symbol"
}

/** Format a fiat amount with two decimal places. */
fun BigDecimal.formatFiat(currencySymbol: String = "$"): String =
    "$currencySymbol${setScale(2, RoundingMode.HALF_UP).toPlainString()}"

/** Format a Unix timestamp (seconds) for display. */
fun Long.toFormattedDate(pattern: String = Constants.DATETIME_FORMAT): String {
    val sdf = SimpleDateFormat(pattern, Locale.getDefault())
    return sdf.format(Date(this * 1000L))
}

/** Validate a basic Ethereum-style hex address. */
fun String.isValidAddress(): Boolean =
    matches(Regex("^0x[0-9a-fA-F]{40}$"))

/** Safe substring that doesn't throw on out-of-bounds indices. */
fun String.safeSubstring(start: Int, end: Int): String {
    val safeStart = start.coerceIn(0, length)
    val safeEnd = end.coerceIn(safeStart, length)
    return substring(safeStart, safeEnd)
}
