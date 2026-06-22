package com.noone.wallet.data.local.database

import androidx.room.Database
import androidx.room.RoomDatabase
import com.noone.wallet.data.local.dao.TransactionDao
import com.noone.wallet.data.local.dao.WalletDao
import com.noone.wallet.data.local.entity.AssetEntity
import com.noone.wallet.data.local.entity.TransactionEntity
import com.noone.wallet.data.local.entity.WalletEntity
import com.noone.wallet.util.Constants

@Database(
    entities = [WalletEntity::class, AssetEntity::class, TransactionEntity::class],
    version = Constants.DATABASE_VERSION,
    exportSchema = true,
)
abstract class WalletDatabase : RoomDatabase() {
    abstract fun walletDao(): WalletDao
    abstract fun transactionDao(): TransactionDao
}
