This work is led by the GSA Identity and Trusted Access Division FICAM Program in coordination with the ICAM Subcommittee of the Federal CIO Council.

# FICAM Playbooks
This repository is a governmentwide collaboration. The content is advancing the maturity of Federal Identity, Credential, and Access Management systems which was previously envisioned in the FICAM Roadmap and Implementation Guidance v2.0.

Additional repositories are under development for contributors to share ICAM implementation guides, code, reference implementations, and solutions.

## General Practices
This content is Vendor neutral. Marketing materials for Commercial Products should not be submitted. If you would like to contribute a page or content which includes Commercial Products and a specific references for development and engineering, please review the Commercial Product trademark or copyright guides from the Product Vendor and reference those guides in your Pull Request.  

## Plain Language
Contributors should consider the audience when submitting content. Plain language benefits a broad audience. Review your proposed content for use of acronyms and specialized jargon before submitting.

## How to Contribute
For information on how to contribute to the site, visit the Contribute page [here](/_pages/contribute.md/).

Direct changes and line edits to the content may be submitted by clicking 'Edit this page'. You do not need to install any software to submit content. You can use GitHub's in-browser editor to edit files and submit a request for your changes to be merged.

## Adding USWDS components

The site uses USWDS 3.14.0 with a tailored stylesheet. Adding component markup does not automatically include that component's CSS.

1. Check [assets/css/uswds-custom.scss](assets/css/uswds-custom.scss) for the component's existing `@forward`. If it is already included, no additional import is needed.
2. For a new component, add its package before the utilities import. For example, to introduce a summary box:

   ```scss
   @forward "usa-summary-box";
   ```

   Package names are available under `node_modules/@uswds/uswds/packages/`. Use the markup and accessibility guidance for the installed version. See the [USWDS package documentation](https://designsystem.digital.gov/components/packages/).
3. Add the component's markup to the appropriate page or template. Keep site-specific styling in [assets/css/index.scss](assets/css/index.scss). All USWDS utilities remain included, so existing spacing, color, and responsive utility classes do not need individual imports.
4. From the repository root, start the site with `npm run local`. Allow dependency installation and Jekyll generation to finish, then open `http://localhost:4000`. When the server is already running, Sass and template changes normally rebuild automatically; changes to `_config.yml` or Ruby plugins require a restart.
5. Check the new component on desktop and mobile, including keyboard focus, open/closed states, and any interactions. Also check the header, navigation, cards, and other pages sharing the stylesheet. A CSS package does not by itself provide JavaScript behavior: the site loads the full USWDS JavaScript bundle, but interactive components still need the correct markup and initialization for their documented usage.

For a build-only check, stop the local server first and run `npm run build`. Avoid running a separate build while the server is generating the same `_site` directory. Check the build output for Sass or Autoprefixer failures.

### How the stylesheet is built

Jekyll compiles `assets/css/uswds-custom.scss` into `_site/assets/css/uswds-custom.css`, using the USWDS package load path in [_config.yml](_config.yml). The shared head loads this stylesheet before the site's custom CSS. Do not edit generated `_site` files or files inside `node_modules`.

[_plugins/asset-helper.rb](_plugins/asset-helper.rb) copies USWDS JavaScript, fonts, and images. It copies the full distribution CSS only when the full stylesheet is selected. [_plugins/autoprefixer.rb](_plugins/autoprefixer.rb) processes generated CSS using the top-level `autoprefixer.overrideBrowserslist` configuration. Keep those settings at the top level, rather than under `assets`.

Before removing a package, check all pages, reusable templates, JavaScript-generated markup, and interactive states. A component unused on the homepage may still be required elsewhere.

### Restore the full USWDS stylesheet

Set the following in `_config.yml`, then stop the server and restart with `npm run local`:

```yaml
uswds_stylesheet: uswds.min.css
```

This restores the full distribution stylesheet while retaining custom site styling. To re-enable the tailored stylesheet, set `uswds_stylesheet: uswds-custom.css` and restart again. Both modes still compile the Sass entry points; if the build fails because of an invalid new import, correct or remove that import as well.

## Public domain

This project is in the worldwide [public domain](/_pages/license.md/). 

> This project is in the public domain within the United States, and copyright and related rights in the work worldwide are waived through the [CC0 1.0 Universal public domain dedication](https://creativecommons.org/publicdomain/zero/1.0/).
>
> All contributions to this project will be released under the CC0 dedication. By submitting a pull request, you are agreeing to comply with this waiver of copyright interest.

## Special Thanks
This site is based on GitHub Pages and Jekyll templates. 

Special thanks to the teams at [18F](https://18f.gsa.gov/), [18F Pages](https://pages.18f.gov/), and [US Digital Services Playbooks](https://playbook.cio.gov/) for their open and transparent model which benefits citizens, government, and technology.
 
