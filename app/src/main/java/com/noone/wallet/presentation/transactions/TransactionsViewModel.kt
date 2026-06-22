package com.noone.wallet.presentation.transactions

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.noone.wallet.domain.model.Transaction
import com.noone.wallet.domain.repository.TransactionRepository
import com.noone.wallet.domain.usecase.transaction.GetTransactionsUseCase
import com.noone.wallet.util.Result
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.launchIn
import kotlinx.coroutines.flow.onEach
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class TransactionsUiState(
    val isLoading: Boolean = true,
    val transactions: List<Transaction> = emptyList(),
    val error: String? = null,
)

@HiltViewModel
class TransactionsViewModel @Inject constructor(
    private val getTransactionsUseCase: GetTransactionsUseCase,
    private val transactionRepository: TransactionRepository,
) : ViewModel() {

    private val _uiState = MutableStateFlow(TransactionsUiState())
    val uiState: StateFlow<TransactionsUiState> = _uiState.asStateFlow()

    init {
        observeTransactions()
        refresh()
    }

    private fun observeTransactions() {
        getTransactionsUseCase().onEach { transactions ->
            _uiState.update { it.copy(transactions = transactions, isLoading = false) }
        }.launchIn(viewModelScope)
    }

    fun refresh() {
        viewModelScope.launch {
            when (val result = transactionRepository.refreshTransactions()) {
                is Result.Error -> _uiState.update { it.copy(error = result.message) }
                else -> Unit
            }
        }
    }
}
