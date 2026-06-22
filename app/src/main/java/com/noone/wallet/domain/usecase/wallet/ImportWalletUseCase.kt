package com.noone.wallet.domain.usecase.wallet

import com.noone.wallet.domain.model.Wallet
import com.noone.wallet.domain.repository.WalletRepository
import com.noone.wallet.util.Constants
import com.noone.wallet.util.Result
import javax.inject.Inject

class ImportWalletUseCase @Inject constructor(
    private val walletRepository: WalletRepository,
) {
    suspend operator fun invoke(seedPhrase: String, password: String): Result<Wallet> {
        val wordCount = seedPhrase.trim().split("\\s+".toRegex()).size
        if (wordCount != Constants.SEED_PHRASE_WORD_COUNT_12 && wordCount != Constants.SEED_PHRASE_WORD_COUNT_24) {
            return Result.Error(IllegalArgumentException("Recovery phrase must be 12 or 24 words."))
        }
        if (password.length < Constants.MIN_PASSWORD_LENGTH) {
            return Result.Error(IllegalArgumentException("Password must be at least ${Constants.MIN_PASSWORD_LENGTH} characters."))
        }
        return walletRepository.importWallet(seedPhrase.trim(), password)
    }
}
