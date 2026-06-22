package com.noone.wallet.domain.model

import java.math.BigDecimal

data class Asset(
    val id: String,
    val name: String,
    val symbol: String,
    val iconUrl: String,
    val balance: BigDecimal,
    val priceUsd: BigDecimal,
    val change24hPercent: Double,
) {
    val balanceUsd: BigDecimal get() = balance.multiply(priceUsd)
    val isPositiveChange: Boolean get() = change24hPercent >= 0
}
