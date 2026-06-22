package com.noone.wallet.domain.usecase.wallet

import com.noone.wallet.domain.model.Wallet
import com.noone.wallet.domain.repository.WalletRepository
import com.noone.wallet.util.Constants
import com.noone.wallet.util.Result
import javax.inject.Inject

class CreateWalletUseCase @Inject constructor(
    private val walletRepository: WalletRepository,
) {
    suspend operator fun invoke(name: String, password: String): Result<Wallet> {
        if (password.length < Constants.MIN_PASSWORD_LENGTH) {
            return Result.Error(IllegalArgumentException("Password must be at least ${Constants.MIN_PASSWORD_LENGTH} characters."))
        }
        return walletRepository.createWallet(name, password)
    }
}
