package com.noone.wallet.data.remote.dto

import com.google.gson.annotations.SerializedName

data class TransactionListResponseDto(
    @SerializedName("transactions") val transactions: List<TransactionDto>,
)

data class TransactionDto(
    @SerializedName("id") val id: String,
    @SerializedName("hash") val hash: String,
    @SerializedName("type") val type: String,
    @SerializedName("status") val status: String,
    @SerializedName("amount") val amount: String,
    @SerializedName("symbol") val symbol: String,
    @SerializedName("from_address") val fromAddress: String,
    @SerializedName("to_address") val toAddress: String,
    @SerializedName("fee") val fee: String,
    @SerializedName("timestamp") val timestamp: Long,
    @SerializedName("confirmations") val confirmations: Int,
)

data class SendTransactionRequestDto(
    @SerializedName("to_address") val toAddress: String,
    @SerializedName("amount") val amount: String,
    @SerializedName("asset_id") val assetId: String,
)
