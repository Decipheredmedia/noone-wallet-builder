package com.noone.wallet.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "transactions")
data class TransactionEntity(
    @PrimaryKey val id: String,
    val hash: String,
    val type: String,        // "SENT" | "RECEIVED"
    val status: String,      // "PENDING" | "CONFIRMED" | "FAILED"
    val amount: String,
    val symbol: String,
    val fromAddress: String,
    val toAddress: String,
    val fee: String,
    val timestamp: Long,
    val confirmations: Int,
)
