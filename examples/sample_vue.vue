<template>
  <div class="app">
    <!-- Header -->
    <header class="site-header" role="banner">
      <div class="container">
        <h1 class="site-logo">
          <router-link to="/" aria-label="Homepage">DesignCo</router-link>
        </h1>
        <nav aria-label="Main navigation">
          <ul class="site-nav">
            <li><a href="#features">Features</a></li>
            <li><a href="#about">About</a></li>
            <li><a href="#contact">Contact</a></li>
          </ul>
        </nav>
      </div>
    </header>

    <!-- Main Content -->
    <main id="main-content">
      <!-- Hero Section -->
      <section class="hero" aria-labelledby="hero-heading">
        <div class="container">
          <h2 id="hero-heading">Building Better Digital Experiences</h2>
          <p class="hero-description">
            We create thoughtful, user-centered designs that balance
            aesthetics with functionality. Our approach puts accessibility first.
          </p>
          <div class="hero-actions">
            <a href="#features" class="btn btn-primary" role="button">Explore Features</a>
            <a href="#contact" class="btn btn-secondary" role="button">Get in Touch</a>
          </div>
        </div>
      </section>

      <!-- Features Section -->
      <section class="features" id="features" aria-labelledby="features-heading">
        <div class="container">
          <h2 id="features-heading">Key Features</h2>
          <div class="features-grid">
            <article
              v-for="feature in features"
              :key="feature.id"
              class="feature-card"
            >
              <img
                :src="feature.image"
                :alt="feature.alt"
                loading="lazy"
                class="feature-image"
              />
              <h3>{{ feature.title }}</h3>
              <p>{{ feature.description }}</p>
            </article>
          </div>
        </div>
      </section>

      <!-- Stats Section -->
      <section class="stats" id="stats" aria-labelledby="stats-heading">
        <div class="container">
          <h2 id="stats-heading" class="visually-hidden">Statistics</h2>
          <div class="stats-grid">
            <div v-for="stat in stats" :key="stat.label" class="stat-item">
              <h3>{{ stat.value }}</h3>
              <p>{{ stat.label }}</p>
            </div>
          </div>
        </div>
      </section>

      <!-- Contact Section -->
      <section class="contact" id="contact" aria-labelledby="contact-heading">
        <div class="container">
          <h2 id="contact-heading">Get in Touch</h2>
          <form class="contact-form" @submit.prevent="handleSubmit">
            <div class="form-group">
              <label for="name">Name</label>
              <input
                id="name"
                v-model="form.name"
                type="text"
                placeholder="Your name"
                required
                aria-required="true"
              />
            </div>
            <div class="form-group">
              <label for="email">Email</label>
              <input
                id="email"
                v-model="form.email"
                type="email"
                placeholder="your@email.com"
                required
                aria-required="true"
              />
            </div>
            <div class="form-group">
              <label for="message">Message</label>
              <textarea
                id="message"
                v-model="form.message"
                placeholder="Your message"
                rows="4"
                required
                aria-required="true"
              ></textarea>
            </div>
            <button type="submit" class="btn btn-primary">Send Message</button>
          </form>
        </div>
      </section>
    </main>

    <!-- Footer -->
    <footer class="site-footer" role="contentinfo">
      <div class="container">
        <p>&copy; 2024 DesignCo. All rights reserved.</p>
      </div>
    </footer>
  </div>
</template>

<script>
export default {
  name: 'App',
  data() {
    return {
      features: [
        {
          id: 1,
          title: 'Responsive Design',
          description: 'Layouts that adapt gracefully across all device sizes for a consistent experience.',
          image: 'https://picsum.photos/seed/vue1/400/250',
          alt: 'Responsive design showcase on multiple devices',
        },
        {
          id: 2,
          title: 'Accessibility First',
          description: 'Built with WCAG guidelines in mind, ensuring inclusive experiences for all users.',
          image: 'https://picsum.photos/seed/vue2/400/250',
          alt: 'Accessibility features demonstration',
        },
        {
          id: 3,
          title: 'Design System',
          description: 'Consistent design tokens and component patterns for visual harmony.',
          image: 'https://picsum.photos/seed/vue3/400/250',
          alt: 'Design system tokens and components',
        },
      ],
      stats: [
        { value: '99.9%', label: 'Uptime Guarantee' },
        { value: '50+', label: 'Design Components' },
        { value: '10k+', label: 'Happy Users' },
        { value: '4.9/5', label: 'User Rating' },
      ],
      form: {
        name: '',
        email: '',
        message: '',
      },
    };
  },
  methods: {
    handleSubmit() {
      alert('Form submitted!');
      this.form = { name: '', email: '', message: '' };
    },
  },
};
</script>

<style>
/* ===== Design Tokens ===== */
:root {
  --color-primary: #1a73e8;
  --color-primary-hover: #1557b0;
  --color-text-primary: #202124;
  --color-text-secondary: #5f6368;
  --color-text-muted: #9aa0a6;
  --color-bg-primary: #ffffff;
  --color-bg-secondary: #f8f9fa;
  --color-border: #dadce0;
  --font-family-base: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-size-sm: 0.875rem;
  --font-size-base: 1rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.25rem;
  --font-size-2xl: 1.5rem;
  --font-size-3xl: 2rem;
  --font-size-4xl: 2.5rem;
  --line-height-tight: 1.25;
  --line-height-normal: 1.5;
  --line-height-relaxed: 1.75;
  --spacing-xs: 4px;
  --spacing-sm: 8px;
  --spacing-md: 16px;
  --spacing-lg: 24px;
  --spacing-xl: 32px;
  --spacing-2xl: 48px;
  --spacing-3xl: 64px;
  --radius-sm: 4px;
  --radius-md: 8px;
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
  --shadow-md: 0 4px 6px rgba(0, 0, 0, 0.1);
  --transition-fast: 150ms ease;
  --transition-normal: 250ms ease;
}

/* ===== Reset ===== */
*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: var(--font-family-base);
  font-size: var(--font-size-base);
  line-height: var(--line-height-normal);
  color: var(--color-text-primary);
  background-color: var(--color-bg-primary);
}

/* ===== Layout ===== */
.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 var(--spacing-md);
}

/* ===== Header ===== */
.site-header {
  padding: var(--spacing-lg) 0;
  border-bottom: 1px solid var(--color-border);
}

.site-header .container {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.site-logo a {
  font-size: var(--font-size-xl);
  font-weight: 700;
  color: var(--color-primary);
  text-decoration: none;
}

.site-nav {
  display: flex;
  gap: var(--spacing-lg);
  list-style: none;
}

.site-nav a {
  color: var(--color-text-secondary);
  text-decoration: none;
  font-size: var(--font-size-sm);
  transition: color var(--transition-fast);
}

.site-nav a:hover {
  color: var(--color-primary);
}

/* ===== Hero ===== */
.hero {
  padding: var(--spacing-3xl) 0;
  text-align: center;
  background-color: var(--color-bg-secondary);
}

.hero h2 {
  font-size: var(--font-size-4xl);
  font-weight: 700;
  line-height: var(--line-height-tight);
  color: var(--color-text-primary);
  margin-bottom: var(--spacing-md);
}

.hero-description {
  font-size: var(--font-size-lg);
  color: var(--color-text-secondary);
  max-width: 640px;
  margin: 0 auto var(--spacing-xl);
  line-height: var(--line-height-relaxed);
}

.hero-actions {
  display: flex;
  gap: var(--spacing-md);
  justify-content: center;
}

/* ===== Buttons ===== */
.btn {
  display: inline-block;
  padding: var(--spacing-sm) var(--spacing-lg);
  font-size: var(--font-size-base);
  font-weight: 500;
  border-radius: var(--radius-md);
  text-decoration: none;
  transition: background-color var(--transition-fast), box-shadow var(--transition-fast);
}

.btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.btn-primary {
  background-color: var(--color-primary);
  color: var(--color-bg-primary);
  border: none;
  cursor: pointer;
}

.btn-primary:hover {
  background-color: var(--color-primary-hover);
  box-shadow: var(--shadow-md);
}

.btn-secondary {
  background-color: transparent;
  color: var(--color-primary);
  border: 1px solid var(--color-primary);
}

/* ===== Features ===== */
.features {
  padding: var(--spacing-3xl) 0;
}

.features h2 {
  font-size: var(--font-size-3xl);
  font-weight: 600;
  text-align: center;
  margin-bottom: var(--spacing-2xl);
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--spacing-lg);
}

.feature-card {
  padding: var(--spacing-lg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  transition: box-shadow var(--transition-normal);
}

.feature-card:hover {
  box-shadow: var(--shadow-md);
}

.feature-card h3 {
  font-size: var(--font-size-xl);
  font-weight: 600;
  margin-bottom: var(--spacing-sm);
}

.feature-card p {
  color: var(--color-text-secondary);
  line-height: var(--line-height-relaxed);
}

.feature-image {
  width: 100%;
  height: auto;
  border-radius: var(--radius-sm);
  margin-bottom: var(--spacing-md);
}

/* ===== Stats ===== */
.stats {
  padding: var(--spacing-2xl) 0;
  background-color: var(--color-bg-secondary);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--spacing-lg);
  text-align: center;
}

.stat-item h3 {
  font-size: var(--font-size-3xl);
  font-weight: 700;
  color: var(--color-primary);
  margin-bottom: var(--spacing-xs);
}

.stat-item p {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
}

/* ===== Contact ===== */
.contact {
  padding: var(--spacing-3xl) 0;
}

.contact h2 {
  font-size: var(--font-size-3xl);
  font-weight: 600;
  text-align: center;
  margin-bottom: var(--spacing-xl);
}

.contact-form {
  max-width: 480px;
  margin: 0 auto;
}

.form-group {
  margin-bottom: var(--spacing-md);
}

.form-group label {
  display: block;
  font-size: var(--font-size-sm);
  font-weight: 500;
  margin-bottom: var(--spacing-xs);
  color: var(--color-text-primary);
}

.form-group input,
.form-group textarea {
  width: 100%;
  padding: var(--spacing-sm) var(--spacing-md);
  font-size: var(--font-size-base);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-family: var(--font-family-base);
}

.form-group input:focus,
.form-group textarea:focus {
  outline: 2px solid var(--color-primary);
  outline-offset: 1px;
  border-color: var(--color-primary);
}

/* ===== Footer ===== */
.site-footer {
  padding: var(--spacing-2xl) 0;
  border-top: 1px solid var(--color-border);
  text-align: center;
}

.site-footer p {
  font-size: var(--font-size-sm);
  color: var(--color-text-muted);
}

/* ===== Utility ===== */
.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

/* ===== Responsive ===== */
@media (max-width: 1024px) {
  .features-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  :root {
    --font-size-4xl: 2rem;
    --font-size-3xl: 1.5rem;
  }
  .features-grid {
    grid-template-columns: 1fr;
  }
  .site-header .container {
    flex-direction: column;
    gap: var(--spacing-md);
  }
  .site-nav {
    flex-wrap: wrap;
    justify-content: center;
  }
}

@media (max-width: 480px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
