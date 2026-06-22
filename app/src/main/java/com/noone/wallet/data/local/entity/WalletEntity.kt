package com.noone.wallet.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "wallets")
data class WalletEntity(
    @PrimaryKey val id: String,
    val name: String,
    val address: String,
    val encryptedPrivateKey: String,
    val createdAt: Long,
)
