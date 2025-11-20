document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('processForm');
    const websiteUrlInput = document.getElementById('websiteUrl');
    const submitBtn = document.getElementById('submitBtn');
    const loadingSection = document.getElementById('loadingSection');
    const resultsSection = document.getElementById('resultsSection');
    const errorSection = document.getElementById('errorSection');

    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const websiteUrl = websiteUrlInput.value.trim();
        if (!websiteUrl) {
            showError('Please enter a website URL');
            return;
        }

        // Hide previous results/errors
        resultsSection.style.display = 'none';
        errorSection.style.display = 'none';
        
        // Show loading
        loadingSection.style.display = 'block';
        submitBtn.disabled = true;
        submitBtn.querySelector('.btn-text').style.display = 'none';
        submitBtn.querySelector('.btn-loader').style.display = 'inline';

        // Reset steps
        resetSteps();

        try {
            // Simulate step progression
            setTimeout(() => activateStep(1), 500);
            setTimeout(() => activateStep(2), 2000);
            setTimeout(() => activateStep(3), 4000);

            const response = await fetch('/api/process', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ website_url: websiteUrl })
            });

            const data = await response.json();

            if (data.success) {
                displayResults(data.data);
            } else {
                showError(data.error || 'An error occurred while processing the request');
            }
        } catch (error) {
            showError('Network error: ' + error.message);
        } finally {
            loadingSection.style.display = 'none';
            submitBtn.disabled = false;
            submitBtn.querySelector('.btn-text').style.display = 'inline';
            submitBtn.querySelector('.btn-loader').style.display = 'none';
        }
    });

    function resetSteps() {
        const steps = document.querySelectorAll('.step');
        steps.forEach(step => {
            step.classList.remove('active', 'completed');
        });
    }

    function activateStep(stepNumber) {
        const step = document.getElementById(`step${stepNumber}`);
        if (step) {
            step.classList.add('active');
        }
    }

    function completeSteps() {
        const steps = document.querySelectorAll('.step');
        steps.forEach(step => {
            step.classList.remove('active');
            step.classList.add('completed');
        });
    }

    function displayResults(data) {
        completeSteps();
        
        // Display brand info
        document.getElementById('brandName').textContent = data.brand_name || 'Unknown Brand';
        document.getElementById('brandCategory').textContent = `Category: ${data.category || 'General'}`;

        // Display creatives
        const container = document.getElementById('creativesContainer');
        container.innerHTML = '';

        if (data.ad_creatives && data.ad_creatives.length > 0) {
            data.ad_creatives.forEach((creative, index) => {
                const card = createCreativeCard(creative, index + 1);
                container.appendChild(card);
            });
        } else {
            container.innerHTML = '<p>No ad creatives were generated. Please check if products with SKUs were found on the website.</p>';
        }

        resultsSection.style.display = 'block';
        
        // Scroll to results
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function createCreativeCard(creative, index) {
        const card = document.createElement('div');
        card.className = 'creative-card';

        // Check if we have a generated image
        let imageSection = '';
        if (creative.generated_image_path) {
            const filename = creative.generated_image_path.split('/').pop();
            imageSection = `
                <div class="image-section">
                    <span class="image-label">Generated Ad Creative:</span>
                    <div class="generated-image-container">
                        <img src="/api/images/${filename}" alt="Generated ad creative for ${creative.product_name}" class="generated-image" />
                    </div>
                </div>
            `;
        } else {
            imageSection = `
                <div class="image-section">
                    <span class="image-label">⚠️ Image Generation:</span>
                    <p class="image-note">Image generation requires OpenAI API key. Add OPENAI_API_KEY to your .env file to enable actual image generation.</p>
                </div>
            `;
        }

        // Check if we have a product image (scraped from website)
        let productImageSection = '';
        if (creative.product_image_url) {
            productImageSection = `
                <div class="product-image-section">
                    <span class="product-label">Product Image (from website):</span>
                    <div class="product-image-container">
                        <img src="${creative.product_image_url}" alt="Product image" class="product-image" />
                    </div>
                </div>
            `;
        }

        // Check if we have a reference image
        let referenceImageSection = '';
        if (creative.reference_image_url) {
            referenceImageSection = `
                <div class="reference-image-section">
                    <span class="reference-label">Reference Image (Award-Winning Ad):</span>
                    <div class="reference-image-container">
                        <img src="${creative.reference_image_url}" alt="Reference image" class="reference-image" />
                    </div>
                </div>
            `;
        }

        card.innerHTML = `
            <div class="creative-header">
                <div>
                    <span class="creative-title">Creative #${index}: ${creative.product_name || 'Product'}</span>
                    <span class="style-badge">${creative.reference_style || 'Professional'}</span>
                </div>
                <span class="sku-badge">SKU: ${creative.sku}</span>
            </div>
            ${productImageSection}
            ${referenceImageSection}
            ${imageSection}
            <div class="prompt-section">
                <span class="prompt-label">Image Generation Prompt:</span>
                <div class="prompt-text">${escapeHtml(creative.image_prompt)}</div>
            </div>
        `;

        return card;
    }

    function showError(message) {
        document.getElementById('errorMessage').textContent = message;
        errorSection.style.display = 'block';
        errorSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
});

