package com.noone.wallet.presentation.transactions

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CallMade
import androidx.compose.material.icons.filled.CallReceived
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.noone.wallet.R
import com.noone.wallet.domain.model.Transaction
import com.noone.wallet.domain.model.TransactionStatus
import com.noone.wallet.domain.model.TransactionType
import com.noone.wallet.presentation.theme.ErrorRed
import com.noone.wallet.presentation.theme.PendingYellow
import com.noone.wallet.presentation.theme.SuccessGreen
import com.noone.wallet.util.shortenAddress
import com.noone.wallet.util.toFormattedDate
import java.math.RoundingMode

@Composable
fun TransactionItem(transaction: Transaction, modifier: Modifier = Modifier) {
    val isSent = transaction.type == TransactionType.SENT
    val iconTint = if (isSent) ErrorRed else SuccessGreen
    val amountPrefix = if (isSent) "-" else "+"
    val amountColor = if (isSent) ErrorRed else SuccessGreen
    val statusColor = when (transaction.status) {
        TransactionStatus.CONFIRMED -> SuccessGreen
        TransactionStatus.FAILED -> ErrorRed
        TransactionStatus.PENDING -> PendingYellow
    }
    val statusLabel = when (transaction.status) {
        TransactionStatus.CONFIRMED -> stringResource(R.string.tx_sent).takeIf { isSent } ?: stringResource(R.string.tx_received)
        TransactionStatus.FAILED -> stringResource(R.string.tx_failed)
        TransactionStatus.PENDING -> stringResource(R.string.tx_pending)
    }

    Row(
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(MaterialTheme.colorScheme.surfaceVariant)
            .padding(16.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            modifier = Modifier
                .size(40.dp)
                .clip(CircleShape)
                .background(iconTint.copy(alpha = 0.15f)),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                imageVector = if (isSent) Icons.Default.CallMade else Icons.Default.CallReceived,
                contentDescription = null,
                tint = iconTint,
                modifier = Modifier.size(20.dp),
            )
        }

        Column(modifier = Modifier.weight(1f)) {
            Text(
                text = statusLabel,
                style = MaterialTheme.typography.titleSmall,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                text = if (isSent) {
                    "To: ${transaction.toAddress.shortenAddress()}"
                } else {
                    "From: ${transaction.fromAddress.shortenAddress()}"
                },
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text(
                text = transaction.timestamp.toFormattedDate(),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }

        Column(horizontalAlignment = Alignment.End) {
            Text(
                text = "$amountPrefix${transaction.amount.setScale(6, RoundingMode.DOWN).stripTrailingZeros().toPlainString()} ${transaction.symbol}",
                style = MaterialTheme.typography.titleSmall,
                color = amountColor,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = transaction.status.name.lowercase().replaceFirstChar { it.uppercase() },
                style = MaterialTheme.typography.labelSmall,
                color = statusColor,
            )
        }
    }
}
