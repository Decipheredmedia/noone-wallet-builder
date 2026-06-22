package com.noone.wallet.domain.model

import java.math.BigDecimal

enum class TransactionType { SENT, RECEIVED }

enum class TransactionStatus { PENDING, CONFIRMED, FAILED }

data class Transaction(
    val id: String,
    val hash: String,
    val type: TransactionType,
    val status: TransactionStatus,
    val amount: BigDecimal,
    val symbol: String,
    val fromAddress: String,
    val toAddress: String,
    val fee: BigDecimal,
    val timestamp: Long,
    val confirmations: Int = 0,
)
