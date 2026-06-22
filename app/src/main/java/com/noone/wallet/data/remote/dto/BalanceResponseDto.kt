package com.noone.wallet.data.remote.dto

import com.google.gson.annotations.SerializedName

data class BalanceResponseDto(
    @SerializedName("address") val address: String,
    @SerializedName("assets") val assets: List<AssetDto>,
    @SerializedName("total_usd") val totalUsd: Double,
)

data class AssetDto(
    @SerializedName("id") val id: String,
    @SerializedName("name") val name: String,
    @SerializedName("symbol") val symbol: String,
    @SerializedName("icon_url") val iconUrl: String,
    @SerializedName("balance") val balance: String,
    @SerializedName("price_usd") val priceUsd: String,
    @SerializedName("change_24h_percent") val change24hPercent: Double,
)
