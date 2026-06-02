import React from 'react';

/**
 * React Component Sample for DesignTaste-Engine Testing
 *
 * This component demonstrates:
 * - styled-components CSS-in-JS patterns
 * - JSX structure with semantic HTML
 * - ARIA attributes for accessibility
 * - Inline styles
 */

const Header = styled.header`
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  border-bottom: 1px solid #e0e0e0;
  background-color: #ffffff;
`;

const Logo = styled.h1`
  font-size: 1.5rem;
  font-weight: 700;
  color: #1a73e8;
  margin: 0;
`;

const Nav = styled.nav`
  display: flex;
  gap: 24px;
  list-style: none;
`;

const NavLink = styled.a`
  color: #5f6368;
  text-decoration: none;
  font-size: 0.875rem;
  transition: color 150ms ease;

  &:hover {
    color: #1a73e8;
  }
`;

const Container = styled.div`
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 16px;
`;

const HeroSection = styled.section`
  padding: 64px 0;
  text-align: center;
  background-color: #f8f9fa;
`;

const HeroTitle = styled.h2`
  font-size: 2.5rem;
  font-weight: 700;
  color: #202124;
  margin-bottom: 16px;
`;

const HeroDescription = styled.p`
  font-size: 1.125rem;
  color: #5f6368;
  max-width: 640px;
  margin: 0 auto 32px;
  line-height: 1.75;
`;

const CardGrid = styled.div`
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
  padding: 48px 0;
`;

const Card = styled.article`
  padding: 24px;
  border: 1px solid #dadce0;
  border-radius: 8px;
  transition: box-shadow 250ms ease;

  &:hover {
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
  }
`;

const CardTitle = styled.h3`
  font-size: 1.25rem;
  font-weight: 600;
  margin-bottom: 8px;
  color: #202124;
`;

const CardText = styled.p`
  font-size: 1rem;
  color: #5f6368;
  line-height: 1.5;
`;

const Footer = styled.footer`
  padding: 48px 0;
  border-top: 1px solid #dadce0;
  text-align: center;
`;

const FooterText = styled.p`
  font-size: 0.875rem;
  color: #9aa0a6;
`;

function App() {
  return (
    <div className="app">
      <Header role="banner">
        <Container>
          <Logo>DesignCo</Logo>
          <Nav aria-label="Main navigation">
            <li><NavLink href="#features">Features</NavLink></li>
            <li><NavLink href="#about">About</NavLink></li>
            <li><NavLink href="#contact">Contact</NavLink></li>
          </Nav>
        </Container>
      </Header>

      <main id="main-content">
        <HeroSection aria-labelledby="hero-title">
          <Container>
            <HeroTitle id="hero-title">Building Better Digital Experiences</HeroTitle>
            <HeroDescription>
              We create thoughtful, user-centered designs that balance
              aesthetics with functionality.
            </HeroDescription>
            <div style={{ display: 'flex', gap: '16px', justifyContent: 'center' }}>
              <a
                href="#features"
                className="btn btn-primary"
                role="button"
                style={{
                  padding: '8px 24px',
                  backgroundColor: '#1a73e8',
                  color: '#ffffff',
                  borderRadius: '8px',
                  textDecoration: 'none',
                  fontSize: '1rem',
                }}
              >
                Explore Features
              </a>
              <a
                href="#contact"
                className="btn btn-secondary"
                role="button"
                style={{
                  padding: '8px 24px',
                  border: '1px solid #1a73e8',
                  color: '#1a73e8',
                  borderRadius: '8px',
                  textDecoration: 'none',
                  fontSize: '1rem',
                }}
              >
                Get in Touch
              </a>
            </div>
          </Container>
        </HeroSection>

        <section id="features" aria-labelledby="features-title">
          <Container>
            <h2 id="features-title" style={{ fontSize: '2rem', textAlign: 'center', marginBottom: '48px' }}>
              Key Features
            </h2>
            <CardGrid>
              <Card>
                <img
                  src="https://picsum.photos/seed/react1/400/250"
                  alt="Responsive design showcase"
                  loading="lazy"
                  style={{ width: '100%', height: 'auto', borderRadius: '4px', marginBottom: '16px' }}
                />
                <CardTitle>Responsive Design</CardTitle>
                <CardText>Layouts that adapt gracefully across all device sizes.</CardText>
              </Card>
              <Card>
                <img
                  src="https://picsum.photos/seed/react2/400/250"
                  alt="Accessibility features"
                  loading="lazy"
                  style={{ width: '100%', height: 'auto', borderRadius: '4px', marginBottom: '16px' }}
                />
                <CardTitle>Accessibility First</CardTitle>
                <CardText>Built with WCAG guidelines for inclusive experiences.</CardText>
              </Card>
              <Card>
                <img
                  src="https://picsum.photos/seed/react3/400/250"
                  alt="Design system components"
                  loading="lazy"
                  style={{ width: '100%', height: 'auto', borderRadius: '4px', marginBottom: '16px' }}
                />
                <CardTitle>Design System</CardTitle>
                <CardText>Consistent tokens and patterns for maintainable code.</CardText>
              </Card>
            </CardGrid>
          </Container>
        </section>
      </main>

      <Footer role="contentinfo">
        <Container>
          <FooterText>&copy; 2024 DesignCo. All rights reserved.</FooterText>
        </Container>
      </Footer>
    </div>
  );
}

export default App;
